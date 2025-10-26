import os
from pinecone import Pinecone

from src.config import Config  # your .env config

# Initialize Pinecone client
pc = Pinecone(api_key=Config.PINECONE_API_KEY)

# Define your index name
index_name = "localai-bot"

# Create index if it doesn't exist
pc.create_index_for_model(
    name=index_name,
    cloud="aws",
    region="us-east-1",  # MUST be us-east-1 for free tier
    embed={
        "model": "llama-text-embed-v2",
        "field_map": {"text": "chunk_text"}
    }
)

# Example function to get a bot reply (replace with your logic)
def get_bot_reply(business_id, user_message):
    # For now, just return the user message appended to show it's working
    return f"[Pinecone index {index_name}]: You asked: {user_message}"
