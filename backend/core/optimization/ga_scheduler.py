# File: core/optimization/ga_scheduler.py
import numpy as np
from typing import List, Dict, Any, Tuple, Callable, Optional
import logging
import random
from copy import deepcopy

logger = logging.getLogger(__name__)

class GeneticAlgorithmScheduler:
    """
    Genetic Algorithm for generating initial population of valid train schedules.
    Focuses on constraint satisfaction and diversity for the PSO phase.
    """
    
    def __init__(self, 
                 eligible_trains: List[Dict[str, Any]],
                 available_stabling_bays: int,
                 available_cleaning_bays: int,
                 available_cleaning_staff: int,
                 trains_needed: int,
                 population_size: int = 50,
                 mutation_rate: float = 0.1,
                 crossover_rate: float = 0.8,
                 elitism_count: int = 2):
        
        self.eligible_trains = eligible_trains
        self.num_trains = len(eligible_trains)
        self.available_stabling_bays = available_stabling_bays
        self.available_cleaning_bays = available_cleaning_bays
        self.available_cleaning_staff = available_cleaning_staff
        self.trains_needed = trains_needed
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elitism_count = elitism_count
        
        logger.info(f"GA Scheduler initialized for {self.num_trains} eligible trains, needing {trains_needed}")
    
    def create_individual(self) -> List[int]:
        """
        Create a single individual/schedule that satisfies hard constraints.
        Returns a list of train indices selected for the schedule.
        """
        # Calculate actual capacity limits
        cleaning_capacity = self.available_cleaning_bays * self.available_cleaning_staff
        stabling_capacity = self.available_stabling_bays
        
        # FIXED: Realistic constraint - can't schedule more than available bays
        actual_trains_needed = min(self.trains_needed, stabling_capacity, self.num_trains)
        
        if actual_trains_needed <= 0:
            return []  # No possible schedule
        
        # Create priority-ordered list of trains
        all_indices = list(range(self.num_trains))
        
        # Sort by priority (branding priority first, then low mileage)
        all_indices.sort(key=lambda idx: (
            -self.eligible_trains[idx].get('branding_priority', 0),  # Highest first
            self.eligible_trains[idx].get('mileage', 0)  # Lowest mileage first
        ))
        
        individual = []
        cleaning_slots_used = 0
        
        for train_idx in all_indices:
            if len(individual) >= actual_trains_needed:
                break
                
            train = self.eligible_trains[train_idx]
            needs_cleaning = not train.get('cleaning_done', False)
            
            # Check cleaning capacity constraint
            if needs_cleaning and cleaning_slots_used >= cleaning_capacity:
                continue  # Skip if no cleaning capacity
                
            individual.append(train_idx)
            if needs_cleaning:
                cleaning_slots_used += 1
        
        # If we couldn't fill the schedule, add any available trains
        if len(individual) < actual_trains_needed:
            remaining = actual_trains_needed - len(individual)
            available = [idx for idx in all_indices if idx not in individual]
            individual.extend(available[:remaining])
        
        return individual
    
    def initialize_population(self) -> List[List[int]]:
        """Create initial population of diverse schedules."""
        population = []
        for _ in range(self.population_size):
            individual = self.create_individual()
            population.append(individual)
        return population
    
    def evaluate_fitness(self, individual: List[int]) -> float:
        """
        Evaluate fitness of a schedule. Higher is better (0-100 scale).
        Focuses on constraint satisfaction and basic quality metrics.
        """
        if not individual:
            return 0.01  # Minimum score for empty schedule
        
        # Start with base score for valid schedule
        base_score = 50.0
        fitness = base_score
        
        cleaning_count = 0
        total_mileage = 0
        priority_trains = 0
        sla_compliant = 0
        
        for train_idx in individual:
            train = self.eligible_trains[train_idx]
            
            # Count trains needing cleaning
            needs_cleaning = not train.get('cleaning_done', False)
            if needs_cleaning:
                cleaning_count += 1
            
            # Track mileage for balance
            total_mileage += train.get('mileage', 0)
            
            # Bonus for high priority trains
            if train.get('branding_priority', 0) > 0.7:
                priority_trains += 1
                
            # SLA compliance bonus
            if not train.get('sla_breach_risk', False):
                sla_compliant += 1
        
        # FIXED: Realistic constraint handling with gradual penalties
        cleaning_capacity = self.available_cleaning_bays * self.available_cleaning_staff
        
        # Cleaning capacity penalty (gradual, not binary)
        if cleaning_count > cleaning_capacity:
            overload = cleaning_count - cleaning_capacity
            penalty = min(30.0, overload * 5.0)  # Max 30 point penalty
            fitness -= penalty
        else:
            # Bonus for good utilization (50-90% optimal)
            utilization = cleaning_count / max(1, cleaning_capacity)
            if 0.5 <= utilization <= 0.9:
                fitness += 15.0
        
        # Stabling capacity penalty (CRITICAL - this was missing!)
        if len(individual) > self.available_stabling_bays:
            overload = len(individual) - self.available_stabling_bays
            penalty = min(50.0, overload * 10.0)  # Max 50 point penalty
            fitness -= penalty
        else:
            # Bonus for good stabling utilization
            utilization = len(individual) / max(1, self.available_stabling_bays)
            if 0.6 <= utilization <= 0.9:
                fitness += 20.0
        
        # Bonus for schedule completeness
        if len(individual) == self.trains_needed:
            fitness += 25.0
        else:
            # Penalty for incomplete schedule
            missing = abs(self.trains_needed - len(individual))
            fitness -= min(40.0, missing * 8.0)
        
        # Bonus for mileage balance (500-800 km target)
        avg_mileage = total_mileage / len(individual)
        if 500 <= avg_mileage <= 800:
            fitness += 15.0
        elif avg_mileage > 1200:
            fitness -= 10.0
        
        # Bonus for priority trains and SLA compliance
        fitness += priority_trains * 5.0
        fitness += sla_compliant * 3.0
        
        # Diversity bonus for different train types
        train_types = set()
        for train_idx in individual:
            train = self.eligible_trains[train_idx]
            train_types.add(train.get('train_type', 'unknown'))
        fitness += len(train_types) * 4.0
        
        # Ensure reasonable bounds
        return max(0.01, min(100.0, fitness))  # Keep between 0.01-100
    
    def select_parents(self, population: List[List[int]], fitness_scores: List[float]) -> List[List[int]]:
        """Tournament selection for parents."""
        selected = []
        tournament_size = 3
        
        for _ in range(len(population)):
            # Random tournament
            tournament_indices = random.sample(range(len(population)), tournament_size)
            tournament_fitness = [fitness_scores[i] for i in tournament_indices]
            winner_idx = tournament_indices[np.argmax(tournament_fitness)]
            selected.append(population[winner_idx])
        
        return selected
    
    def crossover(self, parent1: List[int], parent2: List[int]) -> Tuple[List[int], List[int]]:
        """Ordered crossover for scheduling problems."""
        if random.random() > self.crossover_rate:
            return parent1, parent2
        
        # Choose crossover points
        size = len(parent1)
        cx1, cx2 = sorted(random.sample(range(size), 2))
        
        # Initialize children
        child1 = [-1] * size
        child2 = [-1] * size
        
        # Copy middle segment
        child1[cx1:cx2] = parent1[cx1:cx2]
        child2[cx1:cx2] = parent2[cx1:cx2]
        
        # Fill remaining positions
        self._fill_child(child1, parent2, cx1, cx2)
        self._fill_child(child2, parent1, cx1, cx2)
        
        return child1, child2
    
    def _fill_child(self, child: List[int], parent: List[int], cx1: int, cx2: int):
        """Helper method for ordered crossover."""
        size = len(child)
        current_pos = cx2
        parent_pos = cx2
        
        while -1 in child:
            if current_pos >= size:
                current_pos = 0
            if parent_pos >= size:
                parent_pos = 0
            
            if parent[parent_pos] not in child:
                child[current_pos] = parent[parent_pos]
                current_pos += 1
            
            parent_pos += 1
    
    def mutate(self, individual: List[int]) -> List[int]:
        """Swap mutation operator."""
        if random.random() > self.mutation_rate:
            return individual
        
        mutated = individual.copy()
        idx1, idx2 = random.sample(range(len(mutated)), 2)
        mutated[idx1], mutated[idx2] = mutated[idx2], mutated[idx1]
        
        return mutated
    
    def evolve(self, max_generations: int = 100) -> List[List[int]]:
        """
        Run genetic algorithm evolution.
        Returns a population of valid schedules for PSO refinement.
        """
        population = self.initialize_population()
        best_fitness_history = []
        no_improvement_count = 0
        
        for generation in range(max_generations):
            # Evaluate fitness
            fitness_scores = [self.evaluate_fitness(ind) for ind in population]
            best_fitness = max(fitness_scores)
            best_fitness_history.append(best_fitness)
            
            # FIXED: Early stopping if we reach optimal fitness
            # FIXED: More realistic early stopping condition
            if best_fitness >= 85.0:  # Good enough score (0-100 scale)
                logger.info(f"Early stopping at generation {generation}: Good fitness reached")
                break
                
            # Check for improvement
            if generation > 0 and best_fitness <= best_fitness_history[-2]:
                no_improvement_count += 1
            else:
                no_improvement_count = 0
                
            if no_improvement_count >= 10:  # Stop if no improvement for 10 generations
                logger.info(f"Early stopping at generation {generation}: No improvement")
                break
            
            # Elitism: preserve best individuals
            elite_indices = np.argsort(fitness_scores)[-self.elitism_count:]
            new_population = [population[i] for i in elite_indices]
            
            # Selection
            selected_parents = self.select_parents(population, fitness_scores)
            
            # Crossover and mutation
            while len(new_population) < self.population_size:
                parent1, parent2 = random.sample(selected_parents, 2)
                child1, child2 = self.crossover(parent1, parent2)
                
                new_population.append(self.mutate(child1))
                if len(new_population) < self.population_size:
                    new_population.append(self.mutate(child2))
            
            population = new_population
            
            if generation % 20 == 0:
                logger.info(f"Generation {generation}: Best fitness = {best_fitness:.2f}")
        
        logger.info(f"GA completed. Best fitness: {best_fitness_history[-1]:.2f}")
        return population

class HybridScheduler:
    """
    Coordinates the hybrid GA-PSO scheduling process.
    """
    
    def __init__(self, 
                 eligible_trains: List[Dict[str, Any]],
                 pso_weights: Dict[str, float],
                 available_stabling_bays: int = 10,
                 available_cleaning_bays: int = 2,
                 available_cleaning_staff: int = 3,
                 trains_needed: int = 12):
        
        self.eligible_trains = eligible_trains
        self.pso_weights = pso_weights
        self.available_stabling_bays = available_stabling_bays
        self.available_cleaning_bays = available_cleaning_bays
        self.available_cleaning_staff = available_cleaning_staff
        self.trains_needed = trains_needed
        
        self.ga_scheduler = GeneticAlgorithmScheduler(
            eligible_trains=eligible_trains,
            available_stabling_bays=available_stabling_bays,
            available_cleaning_bays=available_cleaning_bays,
            available_cleaning_staff=available_cleaning_staff,
            trains_needed=trains_needed
        )
    
    def assign_stabling_bays(self, schedule_trains: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Assign stabling bays to trains in the schedule with constraint satisfaction.
        Uses round-robin assignment to ensure fair distribution.
        """
        assigned_trains = []
        available_bays = list(range(1, self.available_stabling_bays + 1))
        
        # Group trains by type for better positioning
        train_groups = {}
        for i, train in enumerate(schedule_trains):
            train_type = train.get('train_type', 'standard')
            if train_type not in train_groups:
                train_groups[train_type] = []
            train_groups[train_type].append((i, train))
        
        # Assign bays round-robin with type consideration
        bay_assignments = {}
        current_bay = 0
        
        for train_type, trains in train_groups.items():
            for idx, train in trains:
                train_copy = train.copy()
                
                # Assign bay (round-robin)
                if available_bays:
                    train_copy['stabling_bay'] = available_bays[current_bay % len(available_bays)]
                    current_bay += 1
                else:
                    train_copy['stabling_bay'] = None
                
                # Assign position based on train characteristics
                if train.get('requires_quick_access', False):
                    train_copy['stabling_position'] = 'head'
                elif train.get('maintenance_required', False):
                    train_copy['stabling_position'] = 'tail'
                else:
                    train_copy['stabling_position'] = 'middle'
                
                assigned_trains.append(train_copy)
        
        return assigned_trains
    
    def update_schedule_with_pso_results(self, schedule: List[Dict[str, Any]], pso_scores: List[float]) -> List[Dict[str, Any]]:
        """
        Update the schedule with PSO optimization results.
        """
        updated_schedule = []
        for i, train in enumerate(schedule):
            train_copy = train.copy()
            if i < len(pso_scores):
                train_copy['utility_score'] = round(pso_scores[i], 3)
                # Update bay assignment based on PSO score (better score → better bay)
                if train_copy.get('stabling_bay') is None and self.available_stabling_bays > 0:
                    # Assign overflow trains to available bays based on score
                    bay_assignment = (i % self.available_stabling_bays) + 1
                    train_copy['stabling_bay'] = bay_assignment
            updated_schedule.append(train_copy)
        return updated_schedule
    
    def generate_schedules(self, 
                      ga_generations: int = 50,
                      pso_iterations: int = 30,
                      num_schedules: int = 5) -> List[Dict[str, Any]]:
        """
        Generate multiple optimized schedules using GA-PSO hybrid approach.
        """
        logger.info("Starting hybrid GA-PSO scheduling...")
        
        # Phase 1: GA for diverse initial population
        ga_population = self.ga_scheduler.evolve(max_generations=ga_generations)
        
        # Select top schedules from GA
        fitness_scores = [self.ga_scheduler.evaluate_fitness(ind) for ind in ga_population]
        top_indices = np.argsort(fitness_scores)[-num_schedules:]
        top_schedules = [ga_population[i] for i in top_indices]
        
        # Convert to train objects with stabling bay assignments
        final_schedules = []
        
        for i, schedule_indices in enumerate(top_schedules):
            schedule_trains = [self.eligible_trains[idx] for idx in schedule_indices]
            
            # Assign stabling bays to each train in the schedule
            assigned_trains = self.assign_stabling_bays(schedule_trains)
            
            # TODO: Integrate PSO optimization here and update assigned_trains
            # pso_scores = self.run_pso_optimization(assigned_trains)
            # assigned_trains = self.update_schedule_with_pso_results(assigned_trains, pso_scores)
            
            final_schedules.append({
                'schedule_id': i + 1,
                'trains': assigned_trains,
                'fitness_score': fitness_scores[top_indices[i]],
                'cleaning_utilization': self._calculate_cleaning_utilization(schedule_trains),
                'stabling_utilization': len(schedule_trains) / self.available_stabling_bays,
                'average_mileage': self._calculate_average_mileage(schedule_trains)
            })
        
        logger.info(f"Generated {len(final_schedules)} candidate schedules with stabling assignments")
        return final_schedules
    
    def _calculate_cleaning_utilization(self, trains: List[Dict[str, Any]]) -> float:
        """Calculate how efficiently cleaning capacity is used."""
        cleaning_needed = sum(1 for train in trains if not train.get('cleaning_done', False))
        total_capacity = self.available_cleaning_bays * self.available_cleaning_staff
        return min(1.0, cleaning_needed / total_capacity) if total_capacity > 0 else 0.0
    
    def _calculate_average_mileage(self, trains: List[Dict[str, Any]]) -> float:
        """Calculate average mileage of trains in schedule."""
        if not trains:
            return 0.0
        total_mileage = sum(train.get('mileage', 0) for train in trains)
        return total_mileage / len(trains)

# Utility function for the API layer
def generate_initial_schedules(eligible_trains: List[Dict[str, Any]],
                              constraints: Dict[str, int],
                              weights: Dict[str, float]) -> List[Dict[str, Any]]:
    """
    Main function to be called from the API endpoint.
    """
    scheduler = HybridScheduler(
        eligible_trains=eligible_trains,
        pso_weights=weights,
        available_stabling_bays=constraints.get('available_stabling_bays', 10),
        available_cleaning_bays=constraints.get('available_cleaning_bays', 2),
        available_cleaning_staff=constraints.get('available_cleaning_staff', 3),
        trains_needed=constraints.get('trains_needed', 12)
    )
    
    return scheduler.generate_schedules()