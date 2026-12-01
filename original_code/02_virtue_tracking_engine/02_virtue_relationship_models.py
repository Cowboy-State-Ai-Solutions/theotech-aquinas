@dataclass
class VirtueRelationship:
    """Defines relationships between virtues"""
    primary_virtue: VirtueType
    secondary_virtue: VirtueType
    relationship_type: str  # "governs", "requires", "enhances", "moderates"
    strength: float  # 0.0 to 1.0
    thomistic_basis: str  # Citation from Aquinas
    
class VirtueHierarchy:
    """Manages hierarchical relationships between virtues"""
    
    def __init__(self):
        self.relationships = self._initialize_thomistic_relationships()
    
    def _initialize_thomistic_relationships(self) -> List[VirtueRelationship]:
        """Initialize virtue relationships based on Thomistic principles"""
        return [
            # Prudence governs all moral virtues (ST II-II, q. 47, a. 6)
            VirtueRelationship(
                VirtueType.PRUDENTIA, VirtueType.IUSTITIA, 
                "governs", 1.0, "ST II-II, q. 47, a. 6"
            ),
            VirtueRelationship(
                VirtueType.PRUDENTIA, VirtueType.FORTITUDO,
                "governs", 1.0, "ST II-II, q. 47, a. 6"
            ),
            VirtueRelationship(
                VirtueType.PRUDENTIA, VirtueType.TEMPERANTIA,
                "governs", 1.0, "ST II-II, q. 47, a. 6"
            ),
            
            # Theological virtues elevate cardinal virtues
            VirtueRelationship(
                VirtueType.CARITAS, VirtueType.IUSTITIA,
                "elevates", 0.9, "ST II-II, q. 23, a. 7"
            ),
            VirtueRelationship(
                VirtueType.FIDES, VirtueType.PRUDENTIA,
                "enhances", 0.8, "ST II-II, q. 4, a. 8"
            ),
            
            # Virtue interconnections
            VirtueRelationship(
                VirtueType.IUSTITIA, VirtueType.FORTITUDO,
                "requires", 0.7, "ST II-II, q. 123, a. 1"
            ),
            VirtueRelationship(
                VirtueType.TEMPERANTIA, VirtueType.FORTITUDO,
                "enhances", 0.6, "ST II-II, q. 141, a. 1"
            ),
        ]
    
    def get_governing_virtue(self, virtue: VirtueType) -> Optional[VirtueType]:
        """Find which virtue governs the given virtue"""
        for rel in self.relationships:
            if rel.secondary_virtue == virtue and rel.relationship_type == "governs":
                return rel.primary_virtue
        return None
    
    def get_influenced_virtues(self, virtue: VirtueType) -> List[VirtueType]:
        """Find virtues influenced by the given virtue"""
        influenced = []
        for rel in self.relationships:
            if rel.primary_virtue == virtue:
                influenced.append(rel.secondary_virtue)
        return influenced
