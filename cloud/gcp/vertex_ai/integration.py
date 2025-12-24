"""
Vertex AI integration for advanced vulnerability analysis
"""
from google.cloud import aiplatform
from typing import Dict, List, Any
import json

class VertexAIAnalyzer:
    def __init__(self, project_id: str, location: str = 'us-central1'):
        self.project_id = project_id
        self.location = location
        aiplatform.init(project=project_id, location=location)
    
    def analyze_vulnerabilities(self, scan_results: Dict[Any, Any]) -> Dict[str, Any]:
        """
        Use Vertex AI to analyze vulnerabilities and provide risk scoring
        """
        vulnerabilities = scan_results.get('vulnerabilities', [])
        
        # Prepare data for ML model
        features = self._extract_features(vulnerabilities)
        
        # Call Vertex AI endpoint (example - adjust based on your model)
        # endpoint = aiplatform.Endpoint('your-endpoint-id')
        # prediction = endpoint.predict(instances=[features])
        
        # For now, return risk analysis
        risk_score = self._calculate_risk_score(vulnerabilities)
        
        return {
            'risk_score': risk_score,
            'recommendations': self._generate_recommendations(vulnerabilities),
            'severity_breakdown': self._analyze_severity(vulnerabilities)
        }
    
    def _extract_features(self, vulnerabilities: List[Dict]) -> List[float]:
        """Extract features from vulnerabilities for ML model"""
        critical_count = sum(1 for v in vulnerabilities if v.get('severity') == 'CRITICAL')
        high_count = sum(1 for v in vulnerabilities if v.get('severity') == 'HIGH')
        total_count = len(vulnerabilities)
        
        return [
            critical_count,
            high_count,
            total_count,
            critical_count / total_count if total_count > 0 else 0,
            high_count / total_count if total_count > 0 else 0
        ]
    
    def _calculate_risk_score(self, vulnerabilities: List[Dict]) -> float:
        """Calculate risk score based on vulnerabilities"""
        weights = {
            'CRITICAL': 10,
            'HIGH': 5,
            'MEDIUM': 2,
            'LOW': 1
        }
        
        score = sum(weights.get(v.get('severity', 'LOW'), 1) for v in vulnerabilities)
        normalized_score = min(score / 100.0, 1.0)  # Normalize to 0-1
        
        return round(normalized_score, 2)
    
    def _generate_recommendations(self, vulnerabilities: List[Dict]) -> List[str]:
        """Generate remediation recommendations"""
        recommendations = []
        
        critical_vulns = [v for v in vulnerabilities if v.get('severity') == 'CRITICAL']
        if critical_vulns:
            recommendations.append(
                f"URGENT: {len(critical_vulns)} critical vulnerabilities detected. "
                "Immediate action required."
            )
        
        high_vulns = [v for v in vulnerabilities if v.get('severity') == 'HIGH']
        if high_vulns:
            recommendations.append(
                f"High priority: {len(high_vulns)} high-severity vulnerabilities. "
                "Update affected packages."
            )
        
        return recommendations
    
    def _analyze_severity(self, vulnerabilities: List[Dict]) -> Dict[str, int]:
        """Analyze severity distribution"""
        severity_counts = {
            'CRITICAL': 0,
            'HIGH': 0,
            'MEDIUM': 0,
            'LOW': 0
        }
        
        for vuln in vulnerabilities:
            severity = vuln.get('severity', 'LOW')
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        return severity_counts

