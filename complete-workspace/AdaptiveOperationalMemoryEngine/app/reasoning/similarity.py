from difflib import SequenceMatcher
from collections import Counter


class SimilarityEngine:
    """
    Similarity engine for comparing behavioral fingerprints.
    
    Scoring:
    - Sequence ordering (60%): SequenceMatcher ratio
    - Token overlap (25%): Jaccard similarity with frequency weighting
    - Service continuity (15%): Normalized overlap
    
    Configurable threshold defaults to 0.5 (50% minimum similarity).
    """

    def __init__(self, similarity_threshold=0.5):
        """
        Initialize similarity engine.
        
        Args:
            similarity_threshold: Minimum similarity score for matches [0.0, 1.0]
        """
        self.similarity_threshold = similarity_threshold

    def compare(self, fp1, fp2):
        """
        Compare two fingerprints.
        
        Args:
            fp1: First fingerprint dict with 'sequence' and 'services'
            fp2: Second fingerprint dict with 'sequence' and 'services'
            
        Returns:
            Similarity score [0.0, 1.0]
        """
        seq1 = fp1["sequence"]
        seq2 = fp2["sequence"]

        # sequence ordering similarity (60%)
        sequence_score = (
            SequenceMatcher(
                None,
                seq1,
                seq2
            ).ratio()
        )

        # token overlap similarity with frequency weighting (25%)
        overlap_score = self._jaccard_with_frequency(seq1, seq2)

        # service continuity (15%)
        service_overlap = len(
            set(fp1["services"])
            &
            set(fp2["services"])
        )
        
        total_services = max(
            len(set(fp1["services"]) | set(fp2["services"])),
            1
        )
        service_score = service_overlap / total_services

        # weighted final similarity
        final_score = (
            sequence_score * 0.60
            +
            overlap_score * 0.25
            +
            service_score * 0.15
        )

        return round(final_score, 4)

    def _jaccard_with_frequency(self, seq1, seq2):
        """
        Compute Jaccard similarity with token frequency weighting.
        
        Accounts for repeated tokens (patterns) in fingerprints.
        """
        if not seq1 and not seq2:
            return 1.0
        
        if not seq1 or not seq2:
            return 0.0

        counter1 = Counter(seq1)
        counter2 = Counter(seq2)

        # intersection: minimum count for each token
        intersection = sum(
            (counter1 & counter2).values()
        )

        # union: maximum count for each token
        union = sum(
            (counter1 | counter2).values()
        )

        if union == 0:
            return 0.0

        return intersection / union

    def get_threshold(self):
        """Return current similarity threshold."""
        return self.similarity_threshold

    def set_threshold(self, threshold):
        """Set new similarity threshold (0.0 to 1.0)."""
        if not 0.0 <= threshold <= 1.0:
            raise ValueError(
                f"Threshold must be in [0.0, 1.0], got {threshold}"
            )
        self.similarity_threshold = threshold
