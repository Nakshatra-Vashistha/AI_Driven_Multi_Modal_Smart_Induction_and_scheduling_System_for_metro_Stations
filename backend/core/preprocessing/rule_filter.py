from typing import List, Dict, Any, Tuple, Optional  # Added Optional
import logging
import math
from datetime import datetime
import pandas as pd 

logger = logging.getLogger(__name__)

class RuleBasedFilter:
    
    @staticmethod
    def _to_bool(value) -> bool:
        """Safely convert various types to boolean, handling NaN"""
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.lower() in ['true', 'yes', '1', 't', 'y']
        return False
    
    @staticmethod
    def _to_int(value, default: int = 0) -> int:
        """Safely convert to integer, handling NaN"""
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        if isinstance(value, (int, float)):
            return int(value)
        if isinstance(value, str):
            try:
                return int(float(value))
            except:
                return default
        return default

    @staticmethod
    def _to_float(value, default: float = 0.0) -> float:
        """Safely convert to float, handling NaN"""
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except:
                return default
        return default

    @staticmethod
    def _parse_branding_priority(priority_str: str) -> int:
        """Convert branding priority to numerical score"""
        if not priority_str or pd.isna(priority_str):
            return 0
        priority_map = {
            'high': 3,
            'medium': 2, 
            'low': 1
        }
        return priority_map.get(priority_str.lower().strip(), 0)

    @staticmethod
    def _parse_risk_level(risk_str: str) -> int:
        """Convert risk level to numerical score"""
        if not risk_str or pd.isna(risk_str):
            return 0
        risk_map = {
            'high': 3,
            'medium': 2,
            'low': 1
        }
        return risk_map.get(risk_str.lower().strip(), 0)

    @staticmethod
    def _parse_date(date_value) -> Optional[datetime]:
        """Safely parse date from various formats"""
        if date_value is None or pd.isna(date_value):
            return None
            
        try:
            if isinstance(date_value, datetime):
                return date_value
            if isinstance(date_value, str):
                # Try multiple date formats
                for fmt in ['%d-%m-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y']:
                    try:
                        return datetime.strptime(date_value, fmt)
                    except ValueError:
                        continue
            return None
        except:
            return None

    # file: rule_filter.py — function: _has_active_branding_contract
    def _has_active_branding_contract(train: Dict[str, Any]) -> bool:
        """Check if train has an active branding contract"""
        brand_partner = train.get('brand_partner')
        
        # No branding partner or empty
        if not brand_partner or pd.isna(brand_partner) or brand_partner == '':
            return False
            
        # Check if we have any contract dates at all
        contract_start = RuleBasedFilter._parse_date(train.get('contract_start'))
        contract_end = RuleBasedFilter._parse_date(train.get('contract_end'))
        
        if not contract_start and not contract_end:
            return False  # No contract dates provided
                
        # Check contract dates
        try:
            today = datetime.now().date()
            
            if contract_start:
                start_date = contract_start.date()
                if start_date > today:
                    return False  # Contract hasn't started
            
            if contract_end:
                end_date = contract_end.date()
                if end_date < today:
                    return False  # Contract expired
                    
            return True
            
        except (ValueError, TypeError) as e:
            logger.warning(f"Invalid contract dates for train {train.get('train_id')}: {e}")
            return False

    @staticmethod
    def _is_branding_contract_breached(train: Dict[str, Any]) -> bool:
        """Check if branding contract is being breached (missed exposure hours)"""
        if not RuleBasedFilter._has_active_branding_contract(train):
            return False
            
        daily_min_exposure = RuleBasedFilter._to_int(train.get('daily_min_exposure_hours', 0), 0)
        served_today = RuleBasedFilter._to_int(train.get('served_today_hours', 0), 0)
        
        # If we've already missed the daily minimum, this is a breach
        return served_today < daily_min_exposure

    # file: rule_filter.py — function: _calculate_maintenance_score
    def _calculate_maintenance_score(train: Dict[str, Any]) -> Tuple[float, List[str]]:
        """Calculate maintenance score and reasons - now returns penalty score instead of binary exclusion"""
        maintenance_penalty = 0.0
        maintenance_reasons = []
        
        # Handle percentage-based metrics with proper defaults
        brake_health = RuleBasedFilter._to_float(train.get('brake_pad_health_pct', 100.0), 100.0)
        bogie_wear = RuleBasedFilter._to_float(train.get('bogie_wear_pct', 0.0), 0.0)
        open_work_orders = RuleBasedFilter._to_int(train.get('open_work_orders', 0), 0)
        
        # Additional metrics
        mileage = RuleBasedFilter._to_float(train.get('mileage', 0.0), 0.0)
        
        # Maintenance scoring - now as penalties instead of exclusions
        if brake_health < 30:
            maintenance_reasons.append(f"Brake pads critical ({brake_health:.1f}%)")
            maintenance_penalty += 0.8  # High penalty
        elif brake_health < 50:
            maintenance_reasons.append(f"Brake pads worn ({brake_health:.1f}%)")
            maintenance_penalty += 0.4  # Moderate penalty
        
        if bogie_wear > 70:
            maintenance_reasons.append(f"Bogie wear high ({bogie_wear:.1f}%)")
            maintenance_penalty += 0.8  # High penalty
        elif bogie_wear > 50:
            maintenance_reasons.append(f"Bogie wear moderate ({bogie_wear:.1f}%)")
            maintenance_penalty += 0.4  # Moderate penalty
        
        if open_work_orders > 2:
            maintenance_reasons.append(f"Multiple open work orders ({open_work_orders})")
            maintenance_penalty += 0.6  # Significant penalty
        elif open_work_orders > 0:
            maintenance_reasons.append(f"Open work orders ({open_work_orders})")
            maintenance_penalty += 0.3  # Minor penalty
        
        if mileage > 50000:
            maintenance_reasons.append(f"High mileage ({mileage:.0f} km)")
            maintenance_penalty += 0.1  # Small penalty
        
        # Don't normalize here - let the caller handle normalization
        return maintenance_penalty, maintenance_reasons
    
    # file: rule_filter.py — function: categorize_trains
    # file: rule_filter.py — function: categorize_trains
    # file: rule_filter.py — function: categorize_trains
    # file: rule_filter.py — function: categorize_trains
    def categorize_trains(trains_data: List[Dict[str, Any]], available_cleaning_bays: int, available_cleaning_staff: int, trains_needed: int = 0) -> Dict[str, List[Dict[str, Any]]]:
        """
        Categorizes trains with relaxed constraints - only hard safety exclusions.
        Always ensures minimum number of eligible trains by promoting from other categories.
        """
        categorized_trains = {
            'eligible': [],
            'soft_constrained': [],  # Trains with penalties but not excluded
            'cleaning_required': [],  # Trains that need cleaning AND resources are available
            'unfit': [],  # Only safety-critical exclusions
        }
        
        logger.info(f"Starting train categorization for {len(trains_data)} trains")
        logger.info(f"Available resources: {available_cleaning_bays} bays, {available_cleaning_staff} staff")
        logger.info(f"Trains needed: {trains_needed}")
        
        # Calculate available cleaning capacity
        has_cleaning_capacity = available_cleaning_bays > 0 and available_cleaning_staff > 0
        
        for train in trains_data:
            # Convert agent objects to dict if needed
            if not isinstance(train, dict):
                train_dict = {
                    'train_id': getattr(train, 'train_id', 'unknown'),
                    'rolling_stock_valid': getattr(train, 'rolling_stock_valid', True),
                    'signalling_valid': getattr(train, 'signalling_valid', True),
                    'telecom_valid': getattr(train, 'telecom_valid', True),
                    'critical_open_issue': getattr(train, 'critical_open_issue', False),
                    'cleaning_done': getattr(train, 'cleaning_done', False),
                    'cleaning_type': getattr(train, 'cleaning_type', 'Routine'),
                    'cleaning_priority': getattr(train, 'cleaning_priority', 'Medium'),
                    'brake_pad_health_pct': getattr(train, 'brake_pad_health_pct', 100.0),
                    'bogie_wear_pct': getattr(train, 'bogie_wear_pct', 0.0),
                    'open_work_orders': getattr(train, 'open_work_orders', 0),
                    'mileage': getattr(train, 'mileage', 0.0),
                    'brand_partner': getattr(train, 'brand_partner', None),
                    'contract_start': getattr(train, 'contract_start', None),
                    'contract_end': getattr(train, 'contract_end', None),
                    'daily_min_exposure_hours': getattr(train, 'daily_min_exposure_hours', 0),
                    'served_today_hours': getattr(train, 'served_today_hours', 0),
                    'branding_priority': getattr(train, 'branding_priority', ''),
                    'revenue_penalty_risk': getattr(train, 'revenue_penalty_risk', '')
                }
                train = train_dict
            
            train_id = train.get('train_id', 'unknown')
            rejection_reasons = []
            
            # Convert values to proper types with NaN handling
            rolling_stock = RuleBasedFilter._to_bool(train.get('rolling_stock_valid', True))
            signalling = RuleBasedFilter._to_bool(train.get('signalling_valid', True))
            telecom = RuleBasedFilter._to_bool(train.get('telecom_valid', True))
            critical_issue = RuleBasedFilter._to_bool(train.get('critical_open_issue', False))
            
            # 1. Check HARD SAFETY CONSTRAINTS only (absolute elimination)
            # Only exclude for safety-critical issues - make this much more lenient
            fitness_valid = True  # Assume valid by default

            # Only check the most critical safety issues
            # Only reject if ALL three critical systems are invalid
            if not rolling_stock and not signalling and not telecom:
                rejection_reasons.append("All safety systems invalid")
                fitness_valid = False

            # Check brake/bogie safety thresholds (only extreme cases)
            brake_health = RuleBasedFilter._to_float(train.get('brake_pad_health_pct', 100.0), 100.0)
            bogie_wear = RuleBasedFilter._to_float(train.get('bogie_wear_pct', 0.0), 0.0)

            # Only reject for extreme safety issues
            if brake_health < 10:  # Very critical safety threshold (was 20)
                rejection_reasons.append(f"Brake pads critically unsafe ({brake_health:.1f}%)")
                fitness_valid = False

            if bogie_wear > 90:  # Very critical safety threshold (was 80)
                rejection_reasons.append(f"Bogie wear critically unsafe ({bogie_wear:.1f}%)")
                fitness_valid = False

            # Critical open issue is still a hard constraint
            if critical_issue:
                rejection_reasons.append("Critical open safety issue")
                fitness_valid = False
            
            # If any hard safety constraint failed, mark as unfit
            if not fitness_valid:
                categorized_trains['unfit'].append({
                    'train_id': train_id,
                    'reasons': rejection_reasons,
                    'original_data': train
                })
                continue
            
            # 3. Check cleaning status
            cleaning_done = RuleBasedFilter._to_bool(train.get('cleaning_done', False))
            cleaning_required = not cleaning_done
            
            # 4. Calculate maintenance penalties (soft constraints)
            maintenance_penalty, maintenance_reasons = RuleBasedFilter._calculate_maintenance_score(train)
            
            # 5. Check branding constraints (soft constraints)
            branding_penalty = 0.0
            has_active_branding = RuleBasedFilter._has_active_branding_contract(train)
            is_branding_breached = RuleBasedFilter._is_branding_contract_breached(train)
            revenue_risk = RuleBasedFilter._parse_risk_level(train.get('revenue_penalty_risk', ''))
            
            if has_active_branding and is_branding_breached:
                # Penalty based on revenue risk
                branding_penalty = revenue_risk * 0.2  # 0.2, 0.4, or 0.6 penalty
                maintenance_reasons.append(f"Branding breach - {train.get('brand_partner')}")
            
            # Calculate total penalty score and normalize to 0-1 range
            total_penalty = min(1.0, maintenance_penalty + branding_penalty)
            
            train_data = {
                'train_id': train_id,
                'requires_cleaning_slot': cleaning_required,
                'requires_stabling_slot': True,  # Default True
                'critical_open_issue': critical_issue,
                'rolling_stock_valid': rolling_stock,
                'signalling_valid': signalling,
                'telecom_valid': telecom,
                'maintenance_notes': maintenance_reasons,
                'mileage': RuleBasedFilter._to_float(train.get('mileage', 0.0), 0.0),
                'penalty_score': total_penalty,
                'original_data': train
            }
            
            # Add cleaning info
            if cleaning_required:
                train_data['cleaning_type'] = train.get('cleaning_type', 'Routine')
                train_data['cleaning_priority'] = train.get('cleaning_priority', 'Medium')
            
            # Add branding info if available
            if has_active_branding:
                train_data.update({
                    'brand_partner': train.get('brand_partner'),
                    'branding_priority': RuleBasedFilter._parse_branding_priority(train.get('branding_priority', '')),
                    'revenue_risk': revenue_risk,
                    'exposure_needed': max(0, RuleBasedFilter._to_int(train.get('daily_min_exposure_hours', 0), 0) - 
                                        RuleBasedFilter._to_int(train.get('served_today_hours', 0), 0)),
                    'served_today': RuleBasedFilter._to_int(train.get('served_today_hours', 0), 0)
                })
            
            # Categorize based on cleaning requirements and penalty severity
            if cleaning_required:
                # Always add to cleaning_required category
                categorized_trains['cleaning_required'].append(train_data)
                # If no cleaning capacity, also add to soft_constrained
                if not has_cleaning_capacity:
                    categorized_trains['soft_constrained'].append(train_data)
            elif total_penalty > 0.5:
                # Train has high penalties but doesn't need cleaning
                categorized_trains['soft_constrained'].append(train_data)
            else:
                categorized_trains['eligible'].append(train_data)
        
        # Store original cleaning_required trains for reference
        original_cleaning_count = len(categorized_trains['cleaning_required'])
        
        # ALWAYS ensure minimum number of eligible trains by promoting from other categories
        if trains_needed > 0:
            current_eligible = len(categorized_trains['eligible'])
            
            if current_eligible < trains_needed:
                shortage = trains_needed - current_eligible
                logger.info(f"Backfilling: Need {shortage} more trains to meet requirement of {trains_needed}")
                
                # Backfill from soft_constrained first (lower penalty)
                if shortage > 0 and categorized_trains['soft_constrained']:
                    num_to_promote = min(shortage, len(categorized_trains['soft_constrained']))
                    logger.info(f"Promoting {num_to_promote} trains from soft_constrained to eligible")
                    
                    promoted_trains = categorized_trains['soft_constrained'][:num_to_promote]
                    for train in promoted_trains:
                        train['backfill_source'] = 'soft_constrained'
                        categorized_trains['eligible'].append(train)
                    
                    # Remove promoted trains from soft_constrained
                    categorized_trains['soft_constrained'] = categorized_trains['soft_constrained'][num_to_promote:]
                    shortage -= num_to_promote
                
                # Backfill from cleaning_required next - but only promote the minimum needed
                if shortage > 0 and categorized_trains['cleaning_required']:
                    num_to_promote = min(shortage, len(categorized_trains['cleaning_required']))
                    logger.info(f"Promoting {num_to_promote} trains from cleaning_required to eligible (leaving {len(categorized_trains['cleaning_required']) - num_to_promote} in cleaning_required)")
                    
                    promoted_trains = categorized_trains['cleaning_required'][:num_to_promote]
                    for train in promoted_trains:
                        train['backfill_source'] = 'cleaning_required'
                        categorized_trains['eligible'].append(train)
                    
                    # Remove promoted trains from cleaning_required
                    categorized_trains['cleaning_required'] = categorized_trains['cleaning_required'][num_to_promote:]
                    shortage -= num_to_promote
                
                # Log final status
                if shortage > 0:
                    logger.warning(f"Could only provide {trains_needed - shortage} trains out of {trains_needed} needed")
                else:
                    logger.info(f"Successfully backfilled to meet {trains_needed} train requirement")
        
        # Log how many cleaning trains remain
        remaining_cleaning = len(categorized_trains['cleaning_required'])
        logger.info(f"Cleaning trains: {original_cleaning_count} originally, {remaining_cleaning} remaining after backfill")
        
        logger.info(f"Categorization complete: "
                f"{len(categorized_trains['eligible'])} eligible, "
                f"{len(categorized_trains['soft_constrained'])} soft-constrained, "
                f"{len(categorized_trains['cleaning_required'])} cleaning-required, "
                f"{len(categorized_trains['unfit'])} unfit.")
        
        return categorized_trains

    @staticmethod
    def _check_branding_urgency(train: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Check if train has urgent branding needs"""
        branding_reasons = []
        is_urgent = False
        
        has_active_branding = RuleBasedFilter._has_active_branding_contract(train)
        is_branding_breached = RuleBasedFilter._is_branding_contract_breached(train)
        branding_priority = RuleBasedFilter._parse_branding_priority(train.get('branding_priority', ''))
        revenue_risk = RuleBasedFilter._parse_risk_level(train.get('revenue_penalty_risk', ''))
        daily_min_exposure = RuleBasedFilter._to_int(train.get('daily_min_exposure_hours', 0), 0)
        served_today = RuleBasedFilter._to_int(train.get('served_today_hours', 0), 0)
        
        if has_active_branding:
            hours_remaining = 24 - datetime.now().hour  # Rough estimate
            exposure_needed = max(0, daily_min_exposure - served_today)
            
            if is_branding_breached:
                urgency = "CRITICAL" if revenue_risk >= 2 else "High"
                branding_reasons.append(f"{urgency} branding breach: {exposure_needed}h needed for {train.get('brand_partner')}")
                is_urgent = True
            
            elif exposure_needed > 0 and hours_remaining < exposure_needed:
                branding_reasons.append(f"Branding urgency: {exposure_needed}h needed in {hours_remaining}h for {train.get('brand_partner')}")
                is_urgent = branding_priority >= 2  # Only urgent for medium/high priority
            
        return is_urgent, branding_reasons