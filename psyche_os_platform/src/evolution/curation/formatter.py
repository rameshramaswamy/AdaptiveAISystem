import pandas as pd
import json
import os

from psyche_os_platform.src.evolution.curation.filter import DeepCleaner

class DatasetBuilder:
    def __init__(self, output_dir="data/datasets"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def create_sft_dataset(self, df: pd.DataFrame, min_score=4):
        """
        Filters high-quality rows and formats for Supervised Fine-Tuning (SFT).
        """
        cleaner = DeepCleaner()
        # 1. Filter
        if 'evaluation' not in df.columns:
            return None
            
        # Extract score from dict
        df['score'] = df['evaluation'].apply(lambda x: x.get('score', 0))
        high_quality = df[df['score'] >= min_score]

        if high_quality.empty:
            print("⚠️ No high-quality data found in this batch.")
            return None

        # 2. Format (Mistral/Llama Instruct Format)
        training_data = []
        for _, row in high_quality.iterrows():
            # Format: { "text": "<s>[INST] ... [/INST] ..." }
            # OPTIMIZATION: Deep Clean
            if not cleaner.is_safe_for_training(row['user_input']):
                continue
            if not cleaner.is_safe_for_training(row['ai_response']):
                continue
            conversation = (
                f"<s>[INST] {row.get('system_prompt', '')}\n"
                f"{row['user_input']} [/INST] "
                f"{row['ai_response']} </s>"
            )
            training_data.append({"text": conversation})

        # 3. Save
        filename = f"sft_dataset_{len(training_data)}_samples.jsonl"
        path = os.path.join(self.output_dir, filename)
        
        with open(path, 'w') as f:
            for item in training_data:
                f.write(json.dumps(item) + "\n")
        
        print(f"✅ Generated SFT Dataset: {path} ({len(training_data)} samples)")
        return path
    
    async def create_dpo_dataset(self, df: pd.DataFrame, teacher_client):
        """
        Creates preference pairs for DPO training.
        """
        dpo_data = []
        
        # Look for BAD responses (Score 1 or 2)
        low_quality = df[df['score'] <= 2]
        
        for _, row in low_quality.iterrows():
            prompt = row['user_input']
            rejected_response = row['ai_response']
            
            # Use Teacher to generate the "Correct" (Chosen) response
            # We assume teacher_client is passed in
            try:
                chosen_response = await teacher_client.generate_text(
                    f"Correct this bad AI response.\nUser: {prompt}\nBad Response: {rejected_response}\nGood Response:"
                )
                
                dpo_data.append({
                    "prompt": prompt,
                    "chosen": chosen_response,
                    "rejected": rejected_response
                })
            except:
                continue

        # Save DPO JSONL
        if dpo_data:
            path = os.path.join(self.output_dir, "dpo_pairs.jsonl")
            with open(path, 'w') as f:
                for item in dpo_data:
                    f.write(json.dumps(item) + "\n")
            print(f"✅ Generated DPO Dataset: {len(dpo_data)} pairs")