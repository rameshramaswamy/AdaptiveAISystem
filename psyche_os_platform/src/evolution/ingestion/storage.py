import os
import gzip
import json
import asyncio
from datetime import datetime

class DataLake:
    def __init__(self, base_path="data/raw_logs"):
        self.base_path = base_path
        os.makedirs(base_path, exist_ok=True)
        self.buffer = []
        self.buffer_size_limit = 100 # Flush every 100 logs
        self.flush_interval = 60 # Seconds

    async def buffer_interaction(self, log_entry: dict):
        self.buffer.append(log_entry)
        
        if len(self.buffer) >= self.buffer_size_limit:
            await self.flush()

    async def flush(self):
        if not self.buffer:
            return

        # OPTIMIZATION: Gzip Compression + Time Partitioning
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        timestamp = int(datetime.utcnow().timestamp())
        
        # File format: interactions_DATE_TIMESTAMP.jsonl.gz
        file_name = f"interactions_{date_str}_{timestamp}.jsonl.gz"
        file_path = os.path.join(self.base_path, file_name)
        
        # Write compressed
        data_to_write = self.buffer.copy()
        self.buffer = [] # Clear immediately
        
        def _write_compressed():
            with gzip.open(file_path, 'wt', encoding='UTF-8') as f:
                for entry in data_to_write:
                    f.write(json.dumps(entry) + "\n")
        
        # Offload blocking I/O to thread
        await asyncio.to_thread(_write_compressed)
        print(f"💾 Flushed {len(data_to_write)} logs to {file_name}")

    def get_logs_for_date(self, date_str: str):
        # Return all .gz files for that date
        return [
            os.path.join(self.base_path, f) 
            for f in os.listdir(self.base_path) 
            if f.startswith(f"interactions_{date_str}") and f.endswith(".gz")
        ]