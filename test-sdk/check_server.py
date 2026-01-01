#!/usr/bin/env python3
"""Test script using httpx instead of requests"""
import httpx
import json

def test_server_connection():
    base_url = "http://localhost:8080/api/v1"
    headers = {"Authorization": "Bearer int_test-project_sk_test123"}
    
    print("🔍 Testing server connection...")
    
    try:
        with httpx.Client() as client:
            # Health check
            health = client.get(f"{base_url}/health")
            print(f"✅ Server health: {health.status_code}")
            
            # Get traces
            traces = client.get(f"{base_url}/traces", headers=headers)
            if traces.status_code == 200:
                data = traces.json()
                print(f"✅ Found {len(data.get('data', []))} traces")
                
                for trace in data.get('data', [])[:3]:
                    print(f"  📊 {trace['name']} - {trace['status']}")
                    
                    detail = client.get(f"{base_url}/traces/{trace['trace_id']}", headers=headers)
                    if detail.status_code == 200:
                        spans = detail.json().get('data', {}).get('spans', [])
                        print(f"     Spans: {len(spans)}")
                        for span in spans:
                            print(f"       - {span['name']} ({span['type']})")
            else:
                print(f"❌ Failed: {traces.status_code}")
                
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_server_connection()
    print("\n📋 API: http://localhost:8080/api/v1/traces")
    print("🌐 Dashboard: http://localhost:8080")
