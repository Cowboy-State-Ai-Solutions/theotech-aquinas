class MoralSyllogism:
    def __init__(self, universal_principle, particular_circumstances):
        self.major_premise = universal_principle
        self.minor_premise = particular_circumstances
        self.conclusion = None
        self.certainty_level = None
    
    def process_judgment(self):
        """Apply universal principle to particular case"""
        
        # Identify morally relevant circumstances
        relevant_factors = extract_moral_factors(self.minor_premise)
        
        # Apply principle through prudential reasoning
        judgment = apply_prudence(
            principle=self.major_premise,
            circumstances=relevant_factors
        )
        
        # Assess certainty of judgment
        self.certainty_level = calculate_certainty(
            principle_clarity=self.major_premise.clarity,
            circumstance_clarity=relevant_factors.clarity,
            prudence_level=self.current_prudence_level
        )
        
        self.conclusion = judgment
        return judgment
