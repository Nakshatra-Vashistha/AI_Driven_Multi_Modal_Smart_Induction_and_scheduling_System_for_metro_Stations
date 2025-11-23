# test_real_data.py
import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from core.preprocessing.data_ingestor import DataIngestor
from core.preprocessing.rule_filter import RuleBasedFilter
from core.optimization.ga_scheduler import generate_initial_population
from core.optimization.pso_negotiator import negotiate_schedule
from core.optimization.objective_function import evaluate_schedule


def test_full_pipeline():
    """End-to-end test: ingestion -> filtering -> optimization -> final schedule"""

    # 1. Initialize components
    ingestor = DataIngestor()
    rule_filter = RuleBasedFilter()

    # 2. Get available dates
    available_dates = ingestor.get_available_dates()
    print(f"📅 Available dates in dataset: {available_dates}")
    if not available_dates:
        print("❌ No dates found in the dataset. Check your file path.")
        return

    # 3. Pick first available date
    date_to_test = available_dates[0]
    print(f"\n🧪 Testing full pipeline with date: {date_to_test}")

    # 4. Fetch raw data
    print(f"📂 Fetching data...")
    all_trains_raw = ingestor.fetch_raw_data(date_to_test)
    print(f"   Success! Raw data fetched: {len(all_trains_raw)} train records.")

    # 5. Apply rule-based filters
    print(f"\n⚙️ Applying business rules and filters...")
    categorized = rule_filter.categorize_trains(
        trains_data=all_trains_raw,
        available_cleaning_bays=2,
        available_cleaning_staff=3
    )
    print(f"   Categorization complete:")
    print(f"     ✅ Eligible: {len(categorized['eligible'])} trains")
    print(f"     🧽 Need cleaning: {len(categorized['cleaning_required'])} trains")
    print(f"     🔧 Need maintenance: {len(categorized['maintenance_required'])} trains")
    print(f"     🚨 Branding critical: {len(categorized['branding_critical'])} trains")
    print(f"     ❌ Unfit: {len(categorized['unfit'])} trains")

    if not categorized['eligible']:
        print("❌ No eligible trains to schedule. Exiting test.")
        return

    # 6. GA Scheduler → Initial population
    print(f"\n🧬 Generating initial schedules with GA...")
    initial_population = generate_initial_population(categorized['eligible'])
    print(f"   Generated {len(initial_population)} candidate schedules.")

    # 7. PSO Negotiator → Optimize schedules
    print(f"\n🤝 Running PSO negotiation...")
    best_schedule = negotiate_schedule(initial_population, evaluate_schedule)
    print(f"   ✅ Negotiation complete. Best schedule found.")

    # 8. Print results
    print("\n🚀 Final Optimized Schedule:")
    for i, train in enumerate(best_schedule, start=1):
        print(f"   {i}. Train {train['train_id']} → Slot: {train.get('slot_time', 'N/A')} | Score: {train.get('fitness_score', 'N/A')}")

    print("\n✅ Full pipeline test completed!")


if __name__ == "__main__":
    test_full_pipeline()
