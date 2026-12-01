class ThomisticVirtueRegistry:
    """Authoritative registry of virtues based on Summa Theologiae"""
    
    def __init__(self):
        self.virtue_definitions = self._initialize_virtue_definitions()
        self.virtue_hierarchy = VirtueHierarchy()
    
    def _initialize_virtue_definitions(self) -> Dict[VirtueType, VirtueDefinition]:
        """Initialize complete virtue definitions from Thomistic sources"""
        return {
            # PRUDENCE - The Charioteer of Virtues
            VirtueType.PRUDENTIA: VirtueDefinition(
                virtue_type=VirtueType.PRUDENTIA,
                category=VirtueCategory.MORAL_CARDINAL,
                latin_name="Prudentia",
                english_name="Prudence",
                definition="Right reason applied to action (recta ratio agibilium)",
                thomistic_source="ST II-II, q. 47, a. 2",
                governing_faculty="practical_intellect",
                object_formal="human_actions_as_orderable_to_ends",
                integral_parts=[
                    "memoria",      # memory of past experiences
                    "intellectus",  # understanding of present
                    "docilitas",    # teachableness
                    "solertia",     # shrewdness
                    "ratio",        # discursive reasoning
                    "providentia",  # foresight
                    "circumspectio", # circumspection
                    "cautio"        # caution
                ],
                subjective_parts=[
                    "prudentia_regnativa",    # prudence of rulers
                    "prudentia_politica",     # political prudence
                    "prudentia_oeconomica",   # domestic prudence
                    "prudentia_monastica"     # individual prudence
                ],
                potential_parts=[
                    "eubulia",      # good counsel
                    "synesis",      # good judgment of ordinary matters
                    "gnome"         # good judgment of exceptional matters
                ],
                connected_virtues=[VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
            ),
            
            # JUSTICE - Giving Each Their Due
            VirtueType.IUSTITIA: VirtueDefinition(
                virtue_type=VirtueType.IUSTITIA,
                category=VirtueCategory.MORAL_CARDINAL,
                latin_name="Iustitia",
                english_name="Justice",
                definition="Constant and perpetual will to give each their due",
                thomistic_source="ST II-II, q. 58, a. 1",
                governing_faculty="will",
                object_formal="right_of_another_person",
                mean_between=None,  # Justice doesn't have a mean
                integral_parts=[
                    "doing_good",
                    "avoiding_evil",
                    "rendering_what_is_due"
                ],
                subjective_parts=[
                    "commutative_justice",    # justice in exchanges
                    "distributive_justice",   # justice in distributions
                    "legal_justice"          # justice toward common good
                ],
                potential_parts=[
                    "religio",        # religion - duty to God
                    "pietas",         # piety - duty to parents/country
                    "observantia",    # observance - respect for superiors
                    "veritas",        # truthfulness
                    "gratitudo",      # gratitude
                    "vindicatio",     # punishment of wrongdoing
                    "liberalitas",    # liberality
                    "affabilitas"     # friendliness
                ],
                prerequisites=[VirtueType.PRUDENTIA],
                connected_virtues=[VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
            ),
            
            # FORTITUDE - Strength in Difficulty
            VirtueType.FORTITUDO: VirtueDefinition(
                virtue_type=VirtueType.FORTITUDO,
                category=VirtueCategory.MORAL_CARDINAL,
                latin_name="Fortitudo",
                english_name="Fortitude",
                definition="Firmness of mind in enduring and attacking difficulties",
                thomistic_source="ST II-II, q. 123, a. 2",
                governing_faculty="irascible_appetite",
                object_formal="arduous_good_in_face_of_danger",
                mean_between=("cowardice", "rashness"),
                integral_parts=[
                    "sustinere",    # endurance/patience in suffering
                    "aggredi"       # attack/assault on difficulties
                ],
                subjective_parts=[
                    "fortitudo_militaris",    # military courage
                    "fortitudo_civilis",      # civic courage
                    "fortitudo_moralis"       # moral courage
                ],
                potential_parts=[
                    "magnanimitas",     # magnanimity - pursuit of great things
                    "magnificentia",    # magnificence - great expenditure
                    "patientia",        # patience in enduring sorrow
                    "perseverantia",    # perseverance despite obstacles
                    "constantia",       # constancy
                    "securitas",        # security/confidence
                    "tolerantia"        # tolerance of hardship
                ],
                prerequisites=[VirtueType.PRUDENTIA],
                connected_virtues=[VirtueType.IUSTITIA, VirtueType.TEMPERANTIA]
            ),
            
            # TEMPERANCE - Moderation in Pleasure
            VirtueType.TEMPERANTIA: VirtueDefinition(
                virtue_type=VirtueType.TEMPERANTIA,
                category=VirtueCategory.MORAL_CARDINAL,
                latin_name="Temperantia",
                english_name="Temperance",
                definition="Moderation in the pursuit of pleasurable goods",
                thomistic_source="ST II-II, q. 141, a. 2",
                governing_faculty="concupiscible_appetite",
                object_formal="pleasures_of_touch",
                mean_between=("insensibility", "intemperance"),
                integral_parts=[
                    "shamefacedness",    # avoiding dishonor
                    "honesty",          # external decorum
                    "abstinence",       # moderation in food
                    "sobriety"          # moderation in drink
                ],
                subjective_parts=[
                    "temperantia_in_eating",
                    "temperantia_in_drinking",
                    "temperantia_in_sexual_matters"
                ],
                potential_parts=[
                    "continentia",      # continence
                    "humilitas",        # humility
                    "modestia",         # modesty in behavior
                    "parcitas",         # frugality
                    "studiositas",      # love of learning vs. curiosity
                    "eutrapelia",       # appropriate humor
                    "clementia",        # clemency
                    "mansuetudo"        # meekness
                ],
                prerequisites=[VirtueType.PRUDENTIA],
                connected_virtues=[VirtueType.IUSTITIA, VirtueType.FORTITUDO]
            ),
            
            # FAITH - Assent to Divine Truth
            VirtueType.FIDES: VirtueDefinition(
                virtue_type=VirtueType.FIDES,
                category=VirtueCategory.THEOLOGICAL,
                latin_name="Fides",
                english_name="Faith",
                definition="Assent of intellect to divine truth on authority of God",
                thomistic_source="ST II-II, q. 4, a. 1",
                governing_faculty="intellect_under_will",
                object_formal="first_truth_as_revealing",
                integral_parts=[
                    "belief_in_unseen_divine_truths",
                    "trust_in_divine_authority",
                    "commitment_to_revealed_truth"
                ],
                potential_parts=[
                    "devotio",          # devotion
                    "oratio",           # prayer
                    "adoratio",         # adoration
                    "sacrificium",      # sacrifice
                    "oblatio",          # offering
                    "reverentia"        # reverence
                ],
                connected_virtues=[VirtueType.SPES, VirtueType.CARITAS]
            ),
            
            # HOPE - Confident Expectation
            VirtueType.SPES: VirtueDefinition(
                virtue_type=VirtueType.SPES,
                category=VirtueCategory.THEOLOGICAL,
                latin_name="Spes",
                english_name="Hope",
                definition="Confident expectation of eternal happiness and divine help",
                thomistic_source="ST II-II, q. 17, a. 1",
                governing_faculty="will",
                object_formal="divine_goodness_as_helpful",
                mean_between=("despair", "presumption"),
                integral_parts=[
                    "confidence_in_divine_help",
                    "expectation_of_eternal_beatitude",
                    "perseverance_in_difficulty"
                ],
                connected_virtues=[VirtueType.FIDES, VirtueType.CARITAS]
            ),
            
            # CHARITY/LOVE - Supreme Virtue
            VirtueType.CARITAS: VirtueDefinition(
                virtue_type=VirtueType.CARITAS,
                category=VirtueCategory.THEOLOGICAL,
                latin_name="Caritas",
                english_name="Charity/Love",
                definition="Love of God for His own sake and neighbor for God's sake",
                thomistic_source="ST II-II, q. 23, a. 1",
                governing_faculty="will",
                object_formal="divine_goodness_as_communicable",
                integral_parts=[
                    "love_of_god_above_all",
                    "love_of_neighbor_for_gods_sake",
                    "love_of_self_in_proper_order"
                ],
                potential_parts=[
                    "beneficentia",     # beneficence
                    "misericordia",     # mercy
                    "eleemosyna",       # almsgiving
                    "correctio",        # fraternal correction
                    "pax",              # peace
                    "concordia"         # concord
                ],
                connected_virtues=[VirtueType.FIDES, VirtueType.SPES]
            ),
            
            # WISDOM - Highest Intellectual Virtue
            VirtueType.SAPIENTIA: VirtueDefinition(
                virtue_type=VirtueType.SAPIENTIA,
                category=VirtueCategory.INTELLECTUAL,
                latin_name="Sapientia",
                english_name="Wisdom",
                definition="Knowledge of divine things through highest causes",
                thomistic_source="ST II-II, q. 45, a. 1",
                governing_faculty="intellect",
                object_formal="highest_causes_and_divine_things",
                integral_parts=[
                    "knowledge_of_ultimate_causes",
                    "judgment_according_to_divine_reasons",
                    "contemplation_of_highest_truth"
                ],
                connected_virtues=[VirtueType.FIDES, VirtueType.CARITAS]
            )
        }
    
    def get_virtue_definition(self, virtue_type: VirtueType) -> VirtueDefinition:
        """Get complete Thomistic definition of virtue"""
        return self.virtue_definitions[virtue_type]
    
    def get_cardinal_virtues(self) -> List[VirtueType]:
        """Get all cardinal virtues"""
        return [v for v in VirtueType if self.virtue_definitions[v].category == VirtueCategory.MORAL_CARDINAL]
    
    def get_theological_virtues(self) -> List[VirtueType]:
        """Get all theological virtues"""
        return [v for v in VirtueType if self.virtue_definitions[v].category == VirtueCategory.THEOLOGICAL]
    
    def get_intellectual_virtues(self) -> List[VirtueType]:
        """Get all intellectual virtues"""
        return [v for v in VirtueType if self.virtue_definitions[v].category == VirtueCategory.INTELLECTUAL]
