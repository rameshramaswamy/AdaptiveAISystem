import os
from onnxruntime.quantization import quantize_dynamic, QuantType

def optimize_vad_model():
    input_model_path = "models/onnx/vad_distilbert.onnx"
    output_model_path = "models/onnx/vad_distilbert_int8.onnx"
    
    if not os.path.exists(input_model_path):
        print(f"❌ Input model not found at {input_model_path}")
        print("Please export the base model first (using huggingface Optimum or torch.onnx.export)")
        return

    print(f"⚖️ Quantizing model: {input_model_path} -> {output_model_path}")
    
    # Dynamic Quantization: Converts weights to Int8, keeps activations as floats
    # Best for BERT-like models on CPU
    quantize_dynamic(
        model_input=input_model_path,
        model_output=output_model_path,
        weight_type=QuantType.QUInt8 # Unsigned 8-bit Integer
    )
    
    original_size = os.path.getsize(input_model_path) / (1024 * 1024)
    new_size = os.path.getsize(output_model_path) / (1024 * 1024)
    
    print(f"✅ Optimization Complete.")
    print(f"   Original Size: {original_size:.2f} MB")
    print(f"   Quantized Size: {new_size:.2f} MB ({original_size/new_size:.1f}x smaller)")

if __name__ == "__main__":
    optimize_vad_model()