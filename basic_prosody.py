# DEPRECATED — superseded by chandas_hash_base_algorithm.py (v2)
# This file is kept for reference only. Do not use in new code.
# All fixes (3-bit encoding, full IV, length padding, better rotations)
# are implemented in the base algorithm file.
import unicodedata
import re
import math
import hashlib
import base64
from typing import List, Tuple, Union, Optional

# ==============================================================================
# 0. CONFIGURATION & METER REGISTRY
# ==============================================================================

class MeterRegistry:
    """
    Registry for Sanskrit Meters (Chandas).
    Determines block size and structural diffusion.
    """
    # Syllable counts (k) for various meters
    REGISTRY = {
        'GAYATRI': 24,   # 8 syllables x 3 padas (or similar structure)
        'ANUSTUBH': 32,  # 8 syllables x 4 padas
        'TRISTUBH': 44,  # 11 syllables x 4 padas
        'JAGATI': 48,    # 12 syllables x 4 padas
    }

    @classmethod
    def get_syllable_count(cls, mid: str) -> int:
        mid = mid.upper()
        if mid not in cls.REGISTRY:
            raise ValueError(f"Unknown Meter ID: {mid}. Available: {list(cls.REGISTRY.keys())}")
        return cls.REGISTRY[mid]

# ==============================================================================
# 1. INPUT HANDLING & NORMALIZATION
# ==============================================================================

class InputNormalizer:
    @staticmethod
    def normalize_unicode(message: Union[str, bytes]) -> str:
        """
        Step 1.1: Unicode Normalization
        Applies NFC to ensure canonical equivalence of glyphs.
        """
        if isinstance(message, bytes):
            # If binary, decode to string (assuming UTF-8) or handle in binary_to_phonetic
            # For this step, we assume we might have raw binary text.
            # Ideally, we treat it as bytes first if it's a file.
            pass 
        
        if not isinstance(message, str):
            # Fallback for raw binary data representation
            return str(message)
            
        return unicodedata.normalize('NFC', message)

    @staticmethod
    def binary_to_phonetic(data: bytes) -> str:
        """
        Step 1.2: Binary to Phonetic Conversion.
        Uses Base64 encoding to map binary bytes to reversible ASCII phonetic tokens.
        """
        return base64.b64encode(data).decode('utf-8')

# ==============================================================================
# 2. SYLLABIFICATION ENGINE
# ==============================================================================

class Syllabifier:
    """
    Step 2: Syllabification
    Uses linguistic rules (Vowel Nucleus) to break text into syllables.
    Includes specific heuristics for Sanskrit (Devanagari) and generic regex for others.
    """

    # Sanskrit Vowel definitions (Independent and Dependent/Matras)
    # This is a simplified subset for demonstration
    SANSKRIT_VOWELS = set("aAiIuUfFxXeEoO")  # Transliteration
    DEVANAGARI_VOWEL_SIGNS = set([
        '\u093E', '\u093F', '\u0940', '\u0941', '\u0942', 
        '\u0947', '\u0948', '\u094B', '\u094C'
    ])
    DEVANAGARI_ANUSVARA = '\u0902'
    DEVANAGARI_VISARGA = '\u0903'
    DEVANAGARI_VIRAMA = '\u094D'

    @staticmethod
    def get_syllables(text: str) -> List[str]:
        # Detect script
        has_devanagari = any('\u0900' <= c <= '\u097F' for c in text)
        
        if has_devanagari:
            return Syllabifier._syllabify_sanskrit(text)
        else:
            return Syllabifier._syllabify_generic(text)

    @staticmethod
    def _syllabify_generic(text: str) -> List[str]:
        """
        Generic syllabification based on vowel patterns (CV structure).
        Fallback for non-Sanskrit languages.
        """
        # Normalize to lowercase for pattern matching
        text = text.lower()
        # Pattern: Consonant clusters followed by a vowel
        # Simple regex approach: [^aeiou]*[aeiou]+
        pattern = re.compile(r'[^aeiouy]*[aeiouy]+(?:[^aeiouy]*$|[^aeiouy](?=[^aeiouy]))?')
        matches = pattern.findall(text)
        # Filter out empty strings caused by punctuation or pure consonants
        return [m for m in matches if len(m) > 0]

    @staticmethod
    def _syllabify_sanskrit(text: str) -> List[str]:
        """
        Rule-based Sanskrit syllabification.
        Logic: Accumulate consonants until a vowel is hit. 
        A syllable ends at a vowel, Anusvara, Visarga, or Virama (end of word).
        """
        syllables = []
        current_syllable = []
        
        for char in text:
            # Check if character is a vowel (independent or dependent/matra)
            is_vowel = ('\u0904' <= char <= '\u0914') or (char in Syllabifier.DEVANAGARI_VOWEL_SIGNS)
            is_modifier = (char == Syllabifier.DEVANAGARI_ANUSVARA or 
                           char == Syllabifier.DEVANAGARI_VISARGA or
                           char == Syllabifier.DEVANAGARI_VIRAMA)
            
            current_syllable.append(char)
            
            # Syllable boundary logic
            if is_vowel or is_modifier:
                syllables.append("".join(current_syllable))
                current_syllable = []
        
        # Append remaining chars if any
        if current_syllable:
            syllables.append("".join(current_syllable))
            
        return syllables

# ==============================================================================
# 3. LAGHU-GURU CLASSIFIER
# ==============================================================================

class ProsodyClassifier:
    """
    Step 3: Laghu-Guru Classification
    Determines binary weight (0 or 1) for each syllable.
    """

    # Long Matras (signs) in Devanagari corresponding to long vowels
    DEVANAGARI_LONG_MATRAS = set([
        '\u093E', # AA
        '\u0940', # II
        '\u0942', # UU
        '\u0947', # E (technically short in some contexts, treated as dipthong/long here)
        '\u0948', # AI
        '\u094B', # O
        '\u094C'  # AU
    ])
    
    # Long Independent Vowels
    DEVANAGARI_LONG_VOWELS = set(['\u0906', '\u0908', '\u090A', '\u090F', '\u0910', '\u0913', '\u0914'])

    @staticmethod
    def classify(syllable: str) -> int:
        """
        Returns 1 (Guru) or 0 (Laghu).
        Rules:
        1. Contains long vowel -> Guru
        2. Ends in Anusvara/Visarga/Conjunct -> Guru
        3. Positionally heavy (last char of syllable is Consonant) -> Guru
        4. Else -> Laghu
        """
        if not syllable:
            return 0 # Empty is Laghu

        # Clean whitespace for checking
        clean_syl = syllable.strip()
        last_char = clean_syl[-1]

        # Check for Long Vowels (Devanagari)
        for char in clean_syl:
            if char in ProsodyClassifier.DEVANAGARI_LONG_MATRAS or char in ProsodyClassifier.DEVANAGARI_LONG_VOWELS:
                return 1 # Guru
        
        # Check for generic long vowels (Latin)
        # Heuristic: if text is latin, check length of vowel sound? 
        # For algorithm simplicity, we assume Sanskrit inputs use the Devanagari logic above.
        # For generic, we assume standard 'CV' is Laghu.
        
        # Rule: Ends in Anusvara or Visarga
        if last_char == '\u0902' or last_char == '\u0903':
            return 1 # Guru

        # Rule: Ends in Consonant (Cluster or Hard Stop)
        # In Devanagari, Virama implies a consonant cluster end.
        if last_char == '\u094D':
            return 1 # Guru
        
        # Generic heuristic: If ends with a non-vowel (consonant) in ASCII
        if clean_syl.isalpha() and not clean_syl[-1].lower() in "aeiou":
            return 1 # Guru

        return 0 # Laghu

# ==============================================================================
# 4. CORE CRYPTOGRAPHIC ENGINE
# ==============================================================================

class ChandasHashEngine:
    def __init__(self):
        self.IV = 0x6A09E667F3BCC908B2FB1366EA957D3E # Standard constant mixed
        self.R = 10 # Finalization rounds

    @staticmethod
    def rotl(val: int, shift: int, bits: int = 256) -> int:
        """Rotate Left"""
        shift %= bits
        return ((val << shift) | (val >> (bits - shift))) & ((1 << bits) - 1)

    @staticmethod
    def rotr(val: int, shift: int, bits: int = 256) -> int:
        """Rotate Right"""
        shift %= bits
        return ((val >> shift) | (val << (bits - shift))) & ((1 << bits) - 1)

    @staticmethod
    def f1(idx: int, bit_val: int, mid: str) -> int:
        """Non-linear mix function for Laghu"""
        # Use simple primes and character codes for determinism
        mid_hash = int(hashlib.sha256(mid.encode()).hexdigest(), 16)
        return (idx * 0x9E3779B9) ^ (bit_val * 0x85EBCA77) ^ mid_hash

    @staticmethod
    def f2(idx: int, bit_val: int, mid: str) -> int:
        """Non-linear mix function for Guru"""
        mid_val = sum(ord(c) for c in mid)
        return (idx * 0x85EBCA77) + (bit_val * 0x9E3779B9) + mid_val

    def compress(self, state: int, block_weights: List[int], mid: str) -> int:
        """
        Step 5: Compression Function
        Iterative processing of a block of weights.
        """
        k = len(block_weights)
        
        # Asymmetric rotation constants
        r1 = 7
        r2 = 11

        for i in range(k):
            weight = block_weights[i]
            
            # Algorithm Logic:
            # Case 1: Laghu (0) -> Rotate Left, XOR
            # Case 2: Guru (1) -> Rotate Right, ADD
            
            if weight == 0: 
                # Laghu Path
                state = self.rotl(state, r1)
                mix_val = self.f1(i, weight, mid)
                state = state ^ mix_val
            else:
                # Guru Path
                state = self.rotr(state, r2)
                mix_val = self.f2(i, weight, mid)
                state = state + mix_val
            
            # Ensure state stays within 256 bits (masking)
            state = state & ((1 << 256) - 1)
            
        return state

# ==============================================================================
# MAIN ALGORITHM ORCHESTRATOR
# ==============================================================================

class ChandasHash:
    def __init__(self):
        self.engine = ChandasHashEngine()

    def hash(self, message: Union[str, bytes], salt: str = "", mid: str = "ANUSTUBH") -> str:
        """
        Main entry point for ChandasHash-v1.
        
        Args:
            message: Input data (Text or Binary)
            salt: Optional salt string
            mid: Meter Identifier (default ANUSTUBH)
            
        Returns:
            Hex string (256-bit digest)
        """
        
        # --- STEP 1: NORMALIZATION ---
        # 1.1 Unicode NFC
        if isinstance(message, bytes):
            # 1.2 Binary to Phonetic
            text_content = InputNormalizer.binary_to_phonetic(message)
        else:
            text_content = InputNormalizer.normalize_unicode(message)
            
        # --- STEP 2: SYLLABIFICATION ---
        syllables = Syllabifier.get_syllables(text_content)
        
        # --- STEP 3: LAGHU-GURU CLASSIFICATION ---
        # Convert sequence of syllables to binary weights [0, 1, 0, 1, ...]
        weights = [ProsodyClassifier.classify(syl) for syl in syllables]
        
        # --- STEP 4: BLOCK FORMATION ---
        k = MeterRegistry.get_syllable_count(mid)
        
        # Padding Logic (Meter-consistent padding)
        # We pad with 1s (Guru) followed by 0s if necessary, or just repeating pattern.
        # Here we use a simple pattern to fill the last block: Pad with '1's.
        original_len = len(weights)
        if original_len % k != 0:
            remainder = k - (original_len % k)
            # Pad with Guru (1)
            weights.extend([1] * remainder)
            
        blocks = [weights[i:i + k] for i in range(0, len(weights), k)]
        
        # --- STEP 5: COMPRESSION ---
        
        # 5.1 State Initialization: IV XOR Hash(Salt || MID)
        # We use standard SHA-256 here solely to generate the entropy for the initialization vector
        # to ensure the internal state starts differently per salt/meter.
        init_material = (salt + mid).encode('utf-8')
        init_hash = hashlib.sha256(init_material).digest()
        init_hash_int = int.from_bytes(init_hash, byteorder='big')
        
        # Truncate init_hash_int to 256 bits for the XOR
        S = self.engine.IV ^ (init_hash_int & ((1 << 256) - 1))
        
        # 5.2 Iterative Block Processing
        for block in blocks:
            S = self.engine.compress(S, block, mid)
            
        # --- STEP 6: FINALIZATION ---
        # 6.1 Final Diffusion Rounds
        for _ in range(self.engine.R):
            S = self.engine.compress(S, [0]*k, mid) # Processing empty block for diffusion
            
        # 6.2 Output Generation
        # Convert to Hex
        hex_digest = format(S, '064x') # 64 chars for 256 bits
        
        return hex_digest

# ==============================================================================
# 7. EXAMPLE USAGE & TESTING
# ==============================================================================

if __name__ == "__main__":
    print(f"{'='*60}")
    print(f"CHANDAS HASH-v1: PROSODY-DRIVEN CRYPTOGRAPHIC HASH")
    print(f"{'='*60}")
    
    # Initialize
    chandas = ChandasHash()
    
    # Example 1: Sanskrit Text (Gayatri Mantra)
    # Note: 'bhur' might be syllabified as bhu-r depending on tokenizer.
    # Expected behavior: Processes based on phonetic rules.
    m1 = "ॐ भूर्भुवः स्वः"
    h1 = chandas.hash(m1, salt="sanskrit_crypto", mid="GAYATRI")
    print(f"Input : {m1}")
    print(f"Meter : GAYATRI (24 syllables)")
    print(f"Hash  : {h1}")
    print("-" * 60)
    
    # Example 2: English Text (Anushtubh - 32 syllables block size)
    m2 = "The quick brown fox jumps over the lazy dog"
    h2 = chandas.hash(m2, mid="ANUSTUBH")
    print(f"Input : {m2}")
    print(f"Meter : ANUSTUBH (32 syllables)")
    print(f"Hash  : {h2}")
    print("-" * 60)
    
    # Example 3: Binary Data
    m3 = b"\x00\x01\x02\x03\x04\x05"
    h3 = chandas.hash(m3, salt="binary_test", mid="TRISTUBH")
    print(f"Input : {m3} (Binary)")
    print(f"Meter : TRISTUBH (44 syllables)")
    print(f"Hash  : {h3}")
    print("-" * 60)
    
    # Verification: Determinism
    h3_check = chandas.hash(m3, salt="binary_test", mid="TRISTUBH")
    print(f"Verification Check: {h3 == h3_check} (Should be True)")
    print(f"{'='*60}")