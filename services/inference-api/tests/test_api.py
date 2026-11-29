"""
Test script for Face Recognition API
"""
import requests
import os

BASE_URL = "http://localhost:8000/api/v1"


def test_health():
    """Test health endpoint"""
    response = requests.get(f"{BASE_URL}/health")
    print("Health Check:", response.json())


def test_add_person(name, image_path):
    """Test adding a person"""
    with open(image_path, 'rb') as f:
        files = {'file': f}
        data = {'name': name}
        response = requests.post(f"{BASE_URL}/person/add", files=files, data=data)
        print(f"Add Person ({name}):", response.json())
        return response.json()


def test_list_persons():
    """Test listing all persons"""
    response = requests.get(f"{BASE_URL}/person/list")
    print("List Persons:", response.json())
    return response.json()


def test_detect(image_path):
    """Test face detection"""
    with open(image_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(f"{BASE_URL}/detect", files=files)
        print("Detect Faces:", response.json())
        return response.json()


def test_recognize(image_path, save_image=False):
    """Test face recognition"""
    with open(image_path, 'rb') as f:
        files = {'file': f}
        params = {'return_image': save_image}
        response = requests.post(f"{BASE_URL}/recognize", files=files, params=params)
        
        if save_image:
            with open('result.jpg', 'wb') as out:
                out.write(response.content)
            print("Recognition result saved to result.jpg")
        else:
            print("Recognize Faces:", response.json())
        
        return response


if __name__ == "__main__":
    print("=== Face Recognition API Test ===\n")
    
    # Test health
    test_health()
    print()
    
    # Add your test images here
    # test_add_person("John Doe", "path/to/john.jpg")
    # test_list_persons()
    # test_detect("path/to/test.jpg")
    # test_recognize("path/to/test.jpg", save_image=True)
    
    print("\nTest completed!")
