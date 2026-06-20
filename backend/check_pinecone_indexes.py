import os
from pinecone import Pinecone
from dotenv import load_dotenv

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

print("Listing Pinecone indexes...")
pc = Pinecone(api_key=PINECONE_API_KEY)

try:
    indexes = pc.list_indexes()
    print(f"Found {len(indexes)} indexes:")
    for idx in indexes:
        desc = pc.describe_index(idx.name)
        print(f"- Name: {idx.name}")
        print(f"  Dimension: {desc.dimension}")
        print(f"  Metric: {desc.metric}")
        print(f"  Status: {desc.status.ready}")
        print(f"  Host: {desc.host}")
        print("-" * 30)
except Exception as e:
    print(f"Error listing indexes: {e}")
