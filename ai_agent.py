import dotenv
import os
from openai import OpenAI


dotenv.load_dotenv()
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
OPENAI_MODEL = 'gpt-4o'
prompt = '''
## Prompt for GPT-4o: Generate YouTube Titles and Thumbnail Concepts in JSON Format

Below is a transcript or outline of a YouTube video. Your task is to generate **30 YouTube title ideas** that would help this video stand out in a competitive landscape, optimized to grab the attention of curious and intelligent viewers.

We’re going to do this by approaching title generation from **six distinct creative angles**, each with **5 titles**:

### 1. Curiosity Gap
- Titles that hint at something fascinating but hold back just enough information to make the viewer *need* to click.
How are you?

'''
client = OpenAI(api_key=OPENAI_API_KEY)
for i in range(0,100):
    response = client.chat.completions.create(
                    model=OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a smart routing agent for a baking company sales assistant. Always respond with valid JSON and make intelligent decisions about when to gather more data vs. when to answer the customer."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0
                )
    print(response)