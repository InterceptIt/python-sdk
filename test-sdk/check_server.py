#!/usr/bin/env python3
"""Test script using httpx to check server connectivity and trace data"""
import httpx
import json

def test_server_connection():
    base_url = "http://localhost:8080/api/v1"
    # Use valid UUID-based API key
    api_key = "int_550e8400-e29b-41d4-a716-446655440099_sk_test123"
    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json"
    }
    
    print("🔍 Testing server connection...")
    
    try:
        with httpx.Client() as client:
            # Health check
            health = client.get(f"{base_url}/health")
            print(f"✅ Server health: {health.status_code}")
            if health.status_code == 200:
                print(f"   Response: {health.json()}")
            
            # Get traces (with required start_time parameter)
            traces = client.get(
                f"{base_url}/traces", 
                headers=headers,
                params={"start_time": "2020-01-01T00:00:00Z", "limit": 20}
            )
            if traces.status_code == 200:
                data = traces.json()
                trace_list = data.get('data', [])
                print(f"✅ Found {len(trace_list)} traces")
                
                for trace in trace_list[:3]:
                    print(f"  📊 {trace.get('name', 'Unknown')} - {trace.get('status', 'Unknown')}")
                    trace_id = trace.get('trace_id')
                    
                    if trace_id:
                        # Get spans for this trace
                        spans_resp = client.get(
                            f"{base_url}/traces/{trace_id}/spans", 
                            headers=headers
                        )
                        if spans_resp.status_code == 200:
                            spans = spans_resp.json().get('data', [])
                            print(f"     Spans: {len(spans)}")
                            for span in spans[:5]:
                                print(f"       - {span.get('name', 'Unknown')} ({span.get('type', 'Unknown')})")
            else:
                print(f"❌ Failed to get traces: {traces.status_code}")
                print(f"   Response: {traces.text}")
                
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_server_connection()
    print("\n📋 API: http://localhost:8080/api/v1/traces")
    print("🌐 Docs: http://localhost:8080/api/docs")
