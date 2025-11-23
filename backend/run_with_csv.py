# run_with_csv.py
from core.preprocessing.data_ingestor import DataIngestor
from core.preprocessing.rule_filter import RuleBasedFilter
from core.optimization.ga_scheduler import HybridScheduler
from core.optimization.pso_optimizer import PSOOptimizer
from core.optimization.objective_function import ObjectiveFunction

if __name__ == "__main__":
    ingestor = DataIngestor()
    rule_filter = RuleBasedFilter()
    obj_fn = ObjectiveFunction()

    # 1. Load trains from CSV for a date
    dates = ingestor.get_available_dates()
    date = dates[0]
    print("Using date:", date)
    trains = ingestor.fetch_raw_data(date)

    # 2. Apply filters
    categorized = rule_filter.categorize_trains(trains, available_cleaning_bays=2, available_cleaning_staff=3)
    eligible = categorized['eligible']
    print("Eligible trains:", len(eligible))

    if not eligible:
        print("No eligible trains, exiting.")
        exit()

    # 3. GA → PSO
    ga = HybridScheduler(population_size=6, generations=10)
    initial_pop = ga.generate_initial_population(eligible)

    pso = PSOOptimizer(num_particles=6, iterations=10)
    best_schedule = pso.run(initial_pop[0])

    # 4. Score
    score, comps = obj_fn.calculate_schedule_score(best_schedule, cleaning_capacity=2, stabling_capacity=6)
    print("Final score:", score)
    for train in best_schedule:
        print(f"🚆 {train['train_id']} -> Bay {train['stabling_bay']}, Score {train['utility_score']}")
