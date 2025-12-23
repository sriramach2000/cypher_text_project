#!/usr/bin/env python3
"""
State-of-the-art semantic analysis backend for cypher_text_project
Uses spaCy for advanced natural language processing and semantic segmentation
"""

import spacy
import json
import sys
from typing import List, Dict, Any
from spacy.lang.en.stop_words import STOP_WORDS

class SemanticAnalyzer:
    """Advanced semantic analysis using spaCy NLP pipeline"""
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """Initialize with spaCy model"""
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            print(f"Warning: Model {model_name} not found. Install with: python -m spacy download {model_name}")
            # Fallback to blank model
            self.nlp = spacy.blank("en")
            
    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Perform comprehensive semantic analysis
        Returns: dict with semantic segments, entities, sentiment, etc.
        """
        doc = self.nlp(text)
        
        # Extract semantic segments based on sentence and clause boundaries
        segments = self._extract_semantic_segments(doc)
        
        # Extract named entities
        entities = [(ent.text, ent.label_, ent.start_char, ent.end_char) for ent in doc.ents]
        
        # Extract noun phrases for additional semantic understanding
        noun_phrases = [chunk.text for chunk in doc.noun_chunks]
        
        # Extract dependencies for syntactic analysis
        dependencies = [(token.text, token.dep_, token.head.text) for token in doc]
        
        # Calculate semantic importance scores
        importance_scores = self._calculate_importance_scores(doc)
        
        return {
            "segments": segments,
            "entities": entities,
            "noun_phrases": noun_phrases,
            "dependencies": dependencies,
            "importance_scores": importance_scores,
            "token_count": len(doc),
            "sentence_count": len(list(doc.sents))
        }
    
    def _extract_semantic_segments(self, doc) -> List[Dict[str, Any]]:
        """Extract semantically meaningful segments"""
        segments = []
        
        # Process by sentences first
        for sent in doc.sents:
            # Further segment by semantic boundaries within sentences
            clause_segments = self._segment_by_clauses(sent)
            segments.extend(clause_segments)
            
        return segments
    
    def _segment_by_clauses(self, sent) -> List[Dict[str, Any]]:
        """Segment sentence by clauses and semantic units"""
        segments = []
        current_segment = []
        current_start = sent.start_char
        
        for token in sent:
            current_segment.append(token)
            
            # Check for clause boundaries
            if self._is_clause_boundary(token):
                if current_segment:
                    segment_span = sent.doc.char_span(current_start, token.idx + len(token.text))
                    segment_text = segment_span.text if segment_span else ""
                    segments.append({
                        "text": segment_text.strip(),
                        "start_char": current_start,
                        "end_char": token.idx + len(token.text),
                        "semantic_type": self._classify_segment_type(current_segment),
                        "importance": self._calculate_segment_importance(current_segment)
                    })
                    current_segment = []
                    current_start = token.idx + len(token.text)
        
        # Add remaining segment
        if current_segment:
            segment_span = sent.doc.char_span(current_start, sent.end_char)
            segment_text = segment_span.text if segment_span else ""
            segments.append({
                "text": segment_text.strip(),
                "start_char": current_start,
                "end_char": sent.end_char,
                "semantic_type": self._classify_segment_type(current_segment),
                "importance": self._calculate_segment_importance(current_segment)
            })
            
        return segments
    
    def _is_clause_boundary(self, token) -> bool:
        """Identify clause boundaries based on syntactic dependencies"""
        # Conjunctions that typically separate clauses
        if token.dep_ in ["cc", "mark"] and token.text.lower() in ["and", "but", "or", "because", "since", "while", "when", "if"]:
            return True
            
        # Punctuation that separates clauses
        if token.text in [".", "!", "?", ";", ":"]:
            return True
            
        # Relative pronouns
        if token.dep_ == "nsubj" and token.text.lower() in ["who", "which", "that"]:
            return True
            
        return False
    
    def _classify_segment_type(self, tokens) -> str:
        """Classify the semantic type of a segment"""
        if not tokens:
            return "unknown"
            
        # Check for question
        if any(token.text in ["?", "what", "how", "why", "when", "where", "who"] for token in tokens):
            return "question"
            
        # Check for exclamation
        if any(token.text in ["!", "wow", "amazing", "great"] for token in tokens):
            return "exclamation"
            
        # Check for condition
        if any(token.text.lower() in ["if", "when", "unless", "provided"] for token in tokens):
            return "condition"
            
        # Check for action/command
        if tokens[0].pos_ == "VERB" and tokens[0].dep_ == "ROOT":
            return "action"
            
        # Default to statement
        return "statement"
    
    def _calculate_segment_importance(self, tokens) -> float:
        """Calculate semantic importance of a segment"""
        if not tokens:
            return 0.0
            
        importance = 0.0
        
        for token in tokens:
            # Named entities are more important
            if token.ent_type_:
                importance += 0.3
                
            # Content words are more important than function words
            if token.pos_ in ["NOUN", "VERB", "ADJ", "ADV"]:
                importance += 0.2
            elif token.pos_ in ["DET", "PREP", "CONJ"]:
                importance += 0.05
                
            # Non-stop words are more important
            if token.text.lower() not in STOP_WORDS:
                importance += 0.1
                
        return importance / len(tokens) if tokens else 0.0
    
    def _calculate_importance_scores(self, doc) -> List[float]:
        """Calculate importance score for each token"""
        scores = []
        
        for token in doc:
            score = 0.0
            
            # Entity tokens are important
            if token.ent_type_:
                score += 0.5
                
            # Content words
            if token.pos_ in ["NOUN", "VERB", "ADJ", "ADV"]:
                score += 0.3
                
            # Non-stop words
            if token.text.lower() not in STOP_WORDS:
                score += 0.2
                
            # Root and subject tokens
            if token.dep_ in ["ROOT", "nsubj", "nsubjpass"]:
                score += 0.3
                
            scores.append(score)
            
        return scores

def main():
    """CLI interface for semantic analysis"""
    if len(sys.argv) != 2:
        print("Usage: python semantic_analysis.py '<text>'")
        sys.exit(1)
        
    text = sys.argv[1]
    
    try:
        analyzer = SemanticAnalyzer()
        result = analyzer.analyze_text(text)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main()