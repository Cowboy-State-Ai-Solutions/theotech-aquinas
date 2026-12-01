class LiteralSenseProcessor:
    def __init__(self):
        self.linguistic_analyzer = OriginalLanguageAnalyzer()
        self.historical_context = HistoricalContextDatabase()
        self.literary_genre_classifier = GenreClassifier()
    
    def process_literal_meaning(self, text_passage):
        """
        Extract direct meaning according to Thomistic principles
        """
        # Analyze original language
        linguistic_analysis = self.linguistic_analyzer.analyze(
            text=text_passage.original_text,
            language=text_passage.original_language
        )
        
        # Determine historical context
        historical_context = self.historical_context.get_context(
            book=text_passage.book,
            chapter=text_passage.chapter,
            period=text_passage.historical_period
        )
        
        # Classify literary genre
        genre = self.literary_genre_classifier.classify(text_passage)
        
        # Apply genre-appropriate interpretation rules
        literal_meaning = apply_genre_rules(
            linguistic_analysis,
            historical_context,
            genre
        )
        
        return {
            'primary_meaning': literal_meaning,
            'confidence_level': calculate_certainty(linguistic_analysis),
            'supporting_evidence': gather_supporting_passages(text_passage),
            'contextual_factors': historical_context
        }
