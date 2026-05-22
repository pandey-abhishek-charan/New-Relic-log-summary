import os
import requests
import json
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv(override=True) 

NEW_RELIC_ACCOUNT_ID = os.getenv("NEW_RELIC_ACCOUNT_ID", "8085447")
NEW_RELIC_USER_KEY = os.getenv("NEW_RELIC_USER_KEY")
AZURE_API_KEY = os.getenv("AZURE_AI_PROJECT_KEY")

endpoint = "https://mukte-mpf3wgbw-eastus2.cognitiveservices.azure.com/"
deployment = "gpt-4o-mini-2"
api_version = "2024-12-01-preview"

NR_GRAPHQL_URL = "https://api.newrelic.com/graphql"

def fetch_logs_from_new_relic():
    if not NEW_RELIC_USER_KEY:
        print("❌ Error: New Relic credentials missing!")
        return []
    # 🟢 Yeh query guarantee karegi ki sabse RECENT 10 logs hi fetch hon
    nrql_query = f"""
    {{
      actor {{
        account(id: {NEW_RELIC_ACCOUNT_ID}) {{
          nrql(query: "SELECT timestamp, logs FROM Log WHERE common.attributes.service = 'abhishek-log-agent' SINCE 24 hours ago ORDER BY timestamp DESC LIMIT 10") {{
            results
          }}
        }}
      }}
    }}
    """
    headers = {"Content-Type": "application/json", "API-Key": NEW_RELIC_USER_KEY}
    try:
        response = requests.post(NR_GRAPHQL_URL, json={"query": nrql_query}, headers=headers)
        if response.status_code == 200:
            print(response.json()['data']['actor']['account']['nrql']['results'])
            return response.json()['data']['actor']['account']['nrql']['results']
        return []
    except Exception as e:
        print(f"❌ NR Error: {e}")
        return []

def generate_ai_summary(raw_logs):
    if not raw_logs:
        return "Abhishek, koi logs nahi mile! 😎"
    
    # Check if key is actually updated

    try:
        logs_text = json.dumps(raw_logs, indent=2)
        system_prompt = "You are an expert DevOps AI Summary Agent. Highlight errors in English."

        client = AzureOpenAI(
            api_version=api_version,
            azure_endpoint=endpoint,
            api_key=AZURE_API_KEY
        )

        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Logs:\n{logs_text}"}
            ],
            model=deployment
        )
        return response.choices[0].message.content

    except Exception as e:
        return f"❌ Azure OpenAI Error: {e}"

if __name__ == "__main__":
    logs = fetch_logs_from_new_relic()
   
    summary = generate_ai_summary(logs)
    print("\n================ 🤖 AGENT SUMMARY REPORT ================")
    print(summary)
    print("=========================================================")