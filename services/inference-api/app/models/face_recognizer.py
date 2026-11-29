import face_recognition
import numpy as np
import json
import os
from typing import List, Tuple, Optional, Dict
import cv2


class FaceRecognizer:
    def __init__(self, db_path: str = "data/embeddings.json", 
                 faces_dir: str = "data/faces",
                 tolerance: float = 0.6):
        """
        Initialize Face Recognizer
        
        Args:
            db_path: Path to JSON file storing face embeddings
            faces_dir: Directory to store face images
            tolerance: Face matching tolerance (lower = more strict)
        """
        self.db_path = db_path
        self.faces_dir = faces_dir
        self.tolerance = tolerance
        
        # Create directories if not exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        os.makedirs(faces_dir, exist_ok=True)
        
        # Load existing database
        self.database = self._load_database()
    
    def _load_database(self) -> Dict:
        """Load face embeddings database from JSON"""
        if os.path.exists(self.db_path):
            with open(self.db_path, 'r', encoding='utf-8') as f:
                db = json.load(f)
                # Convert lists back to numpy arrays
                for person_id in db:
                    db[person_id]['encoding'] = np.array(db[person_id]['encoding'])
                return db
        return {}
    
    def _save_database(self):
        """Save face embeddings database to JSON"""
        db_copy = {}
        for person_id, data in self.database.items():
            db_copy[person_id] = {
                'name': data['name'],
                'encoding': data['encoding'].tolist()  # Convert numpy to list
            }
        
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(db_copy, f, ensure_ascii=False, indent=2)
    
    def add_person(self, name: str, image: np.ndarray, person_id: Optional[str] = None) -> dict:
        """
        Add a new person to the database
        
        Args:
            name: Person's name
            image: Face image as numpy array (BGR format)
            person_id: Optional unique ID (auto-generated if not provided)
            
        Returns:
            Dictionary with person info and success status
        """
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect face locations and encodings
        face_locations = face_recognition.face_locations(rgb_image)
        face_encodings = face_recognition.face_encodings(rgb_image, face_locations)
        
        if len(face_encodings) == 0:
            return {"success": False, "error": "No face detected in image"}
        
        if len(face_encodings) > 1:
            return {"success": False, "error": "Multiple faces detected. Please provide image with single face"}
        
        # Generate person ID if not provided
        if person_id is None:
            person_id = f"person_{len(self.database) + 1}"
        
        # Store encoding
        self.database[person_id] = {
            'name': name,
            'encoding': face_encodings[0]
        }
        
        # Save face image
        face_img_path = os.path.join(self.faces_dir, f"{person_id}.jpg")
        cv2.imwrite(face_img_path, image)
        
        # Save database
        self._save_database()
        
        return {
            "success": True,
            "person_id": person_id,
            "name": name,
            "message": f"Person '{name}' added successfully"
        }
    
    def recognize_faces(self, image: np.ndarray, face_locations: Optional[List] = None) -> List[dict]:
        """
        Recognize faces in an image
        
        Args:
            image: Input image as numpy array (BGR format)
            face_locations: Optional pre-detected face locations [(top, right, bottom, left), ...]
            
        Returns:
            List of dictionaries with recognition results
        """
        if len(self.database) == 0:
            return []
        
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect faces if not provided
        if face_locations is None:
            face_locations = face_recognition.face_locations(rgb_image)
        
        # Get face encodings
        face_encodings = face_recognition.face_encodings(rgb_image, face_locations)
        
        results = []
        for face_encoding, face_location in zip(face_encodings, face_locations):
            # Compare with database
            matches = []
            for person_id, data in self.database.items():
                distance = face_recognition.face_distance([data['encoding']], face_encoding)[0]
                if distance <= self.tolerance:
                    matches.append({
                        'person_id': person_id,
                        'name': data['name'],
                        'distance': float(distance),
                        'confidence': float(1 - distance)
                    })
            
            # Get best match
            if matches:
                best_match = min(matches, key=lambda x: x['distance'])
                top, right, bottom, left = face_location
                results.append({
                    'person_id': best_match['person_id'],
                    'name': best_match['name'],
                    'confidence': best_match['confidence'],
                    'bbox': [left, top, right, bottom],  # Convert to [x1, y1, x2, y2]
                    'recognized': True
                })
            else:
                top, right, bottom, left = face_location
                results.append({
                    'person_id': None,
                    'name': 'Unknown',
                    'confidence': 0.0,
                    'bbox': [left, top, right, bottom],
                    'recognized': False
                })
        
        return results
    
    def delete_person(self, person_id: str) -> dict:
        """Delete a person from database"""
        if person_id not in self.database:
            return {"success": False, "error": f"Person ID '{person_id}' not found"}
        
        name = self.database[person_id]['name']
        del self.database[person_id]
        
        # Delete face image
        face_img_path = os.path.join(self.faces_dir, f"{person_id}.jpg")
        if os.path.exists(face_img_path):
            os.remove(face_img_path)
        
        self._save_database()
        
        return {
            "success": True,
            "message": f"Person '{name}' (ID: {person_id}) deleted successfully"
        }
    
    def list_persons(self) -> List[dict]:
        """List all persons in database"""
        persons = []
        for person_id, data in self.database.items():
            persons.append({
                'person_id': person_id,
                'name': data['name']
            })
        return persons
    
    def get_person_count(self) -> int:
        """Get total number of persons in database"""
        return len(self.database)
