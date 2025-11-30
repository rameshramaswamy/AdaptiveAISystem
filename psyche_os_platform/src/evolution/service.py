import asyncio
from datetime import datetime
from .ingestion.storage import DataLake
from .evaluation.judge import LLMJudge
from .curation.formatter import DatasetBuilder
from .training.trigger import TrainingOrchestrator

class EvolutionaryEngine:
    def __init__(self):
        self.lake = DataLake()
        self.judge = LLMJudge()
        self.builder = DatasetBuilder()
        self.trainer = TrainingOrchestrator()

    async def run_daily_cycle(self):
        """
        Runs the full improvement loop.
        """
        today = datetime.utcnow().strftime("%Y-%m-%d")
        print(f"🔄 Starting Evolutionary Cycle for {today}...")

        # 1. Ingest/Load Logs
        log_path = self.lake.get_logs_for_date(today)
        if not log_path:
            print("   ⚠️ No logs found for today. Skipping.")
            return

        # 2. Evaluate (LLM-as-a-Judge)
        print("   ⚖️ Grading interactions...")
        df_graded = await self.judge.batch_evaluate(log_path)
        
        # 3. Curate (Build Dataset)
        print("   🛠️ Building dataset...")
        dataset_path = self.builder.create_sft_dataset(df_graded)

        # 4. Train (Trigger Job)
        if dataset_path:
            self.trainer.submit_job(dataset_path)
        else:
            print("   zzz No sufficient data to train today.")

        print("✅ Cycle Complete.")