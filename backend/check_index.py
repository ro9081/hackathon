import json, os

data_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'faiss_metadata.json'))
with open(data_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f'Total chunks: {len(data)}')
files = list(set(c['filename'] for c in data))
print(f'Unique files ({len(files)}):')
for f in sorted(files):
    count = sum(1 for c in data if c['filename'] == f)
    print(f'  {f}: {count} chunks')
