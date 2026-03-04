"""
Live test: run one lead through the full Agent(REACH) pipeline.
Prints full output. Tracks cost.
"""
import sys
import json
from pathlib import Path
from dotenv import load_dotenv
import io

# Fix Windows console encoding for Hebrew text
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent.parent))

from harness.main import process_new_lead, read_usage_summary

TEST_LEAD = {
    "lead_id": "test-001",
    "business_name": "מספרה רותם",
    "business_type": "barbershop",
    "city": "תל אביב",
    "phone": "050-0000000",
    "status": "new",
    "service_interest": "appointment_scheduling"
}

print("=" * 60)
print("AGENT(REACH) — FIRST LIVE RUN")
print("Lead:", TEST_LEAD["business_name"], "|", TEST_LEAD["city"])
print("=" * 60)

try:
    result = process_new_lead(TEST_LEAD)
    print("\n✅ PIPELINE RESULT:")
    print(json.dumps(result, indent=2, ensure_ascii=False))
except RuntimeError as e:
    print(f"\n🛑 STOPPED: {e}")
except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
finally:
    summary = read_usage_summary()
    print("\n💰 COST SUMMARY:")
    print(f"   This session: ${summary['today_usd']:.4f}")
    print(f"   All time:     ${summary['total_usd']:.4f}")
    print(f"   API calls:    {summary['call_count']}")
    print("=" * 60)
