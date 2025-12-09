import requests
import sys
import base64
import io
from PIL import Image, ImageDraw
from datetime import datetime
import json

class DeepfakeAPITester:
    def __init__(self, base_url="https://deepfake-detect-12.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0

    def create_test_image(self, format='PNG'):
        """Create a test image with visual features as per image_testing.md requirements"""
        # Create a 200x200 image with visual features (not blank/solid color)
        img = Image.new('RGB', (200, 200), color='white')
        draw = ImageDraw.Draw(img)
        
        # Add visual features - shapes, colors, textures
        draw.rectangle([20, 20, 80, 80], fill='red', outline='black', width=2)
        draw.ellipse([100, 20, 180, 100], fill='blue', outline='green', width=3)
        draw.polygon([(50, 120), (100, 150), (150, 120), (120, 180), (80, 180)], fill='yellow', outline='purple')
        
        # Add some text for more visual features
        draw.text((10, 160), "TEST IMAGE", fill='black')
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        buffer.seek(0)
        
        return buffer.getvalue()

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {}
        
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, timeout=60)
                else:
                    headers['Content-Type'] = 'application/json'
                    response = requests.post(url, json=data, headers=headers, timeout=60)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"Response: {json.dumps(response_data, indent=2)[:500]}...")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:500]}...")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        return self.run_test("Root Endpoint", "GET", "", 200)

    def test_analyze_image(self):
        """Test image analysis endpoint with proper test image"""
        print("\n📸 Creating test image with visual features...")
        
        # Create test image following image_testing.md guidelines
        image_data = self.create_test_image('JPEG')
        
        files = {
            'file': ('test_image.jpg', image_data, 'image/jpeg')
        }
        
        success, response = self.run_test(
            "Analyze Image", 
            "POST", 
            "analyze", 
            200, 
            files=files
        )
        
        if success and isinstance(response, dict):
            # Validate response structure
            required_fields = ['id', 'filename', 'file_type', 'analysis', 'confidence_score', 'is_deepfake', 'timestamp']
            missing_fields = [field for field in required_fields if field not in response]
            
            if missing_fields:
                print(f"❌ Missing required fields: {missing_fields}")
                return False, response
            
            print(f"✅ Analysis result: {response.get('is_deepfake', 'Unknown')} with {response.get('confidence_score', 0)}% confidence")
            return True, response
        
        return success, response

    def test_analyze_unsupported_format(self):
        """Test analysis with unsupported file format"""
        # Create a text file to test unsupported format
        files = {
            'file': ('test.txt', b'This is a text file', 'text/plain')
        }
        
        return self.run_test(
            "Analyze Unsupported Format", 
            "POST", 
            "analyze", 
            400,  # Should return 400 for unsupported format
            files=files
        )

    def test_history_endpoint(self):
        """Test history retrieval endpoint"""
        return self.run_test("Get History", "GET", "history", 200)

    def test_analyze_png_image(self):
        """Test PNG image analysis"""
        print("\n📸 Creating PNG test image...")
        
        image_data = self.create_test_image('PNG')
        
        files = {
            'file': ('test_image.png', image_data, 'image/png')
        }
        
        return self.run_test(
            "Analyze PNG Image", 
            "POST", 
            "analyze", 
            200, 
            files=files
        )

def main():
    print("🚀 Starting Deepfake Detection API Tests")
    print("=" * 50)
    
    tester = DeepfakeAPITester()
    
    # Test sequence
    tests = [
        ("Root Endpoint", tester.test_root_endpoint),
        ("Image Analysis (JPEG)", tester.test_analyze_image),
        ("Image Analysis (PNG)", tester.test_analyze_png_image),
        ("Unsupported Format", tester.test_analyze_unsupported_format),
        ("History Retrieval", tester.test_history_endpoint),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            success, response = test_func()
            results[test_name] = {
                'success': success,
                'response': response
            }
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
            results[test_name] = {
                'success': False,
                'error': str(e)
            }
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    
    # Detailed results
    for test_name, result in results.items():
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        print(f"{status} {test_name}")
        if not result['success'] and 'error' in result:
            print(f"    Error: {result['error']}")
    
    # Check critical functionality
    critical_tests = ["Root Endpoint", "Image Analysis (JPEG)", "History Retrieval"]
    critical_passed = sum(1 for test in critical_tests if results.get(test, {}).get('success', False))
    
    print(f"\nCritical functionality: {critical_passed}/{len(critical_tests)} working")
    
    if critical_passed == len(critical_tests):
        print("🎉 All critical backend functionality is working!")
        return 0
    else:
        print("⚠️  Some critical backend functionality is failing")
        return 1

if __name__ == "__main__":
    sys.exit(main())