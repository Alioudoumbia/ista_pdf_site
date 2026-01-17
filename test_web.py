import requests
try:
    response = requests.get("http://127.0.0.1:8000/", allow_redirects=True)
    print(f"Status: {response.status_code}")
    print(f"Final URL: {response.url}")
except Exception as e:
    print(f"Error: {e}")
