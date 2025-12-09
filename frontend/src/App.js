import { useState } from 'react';
import '@/App.css';
import axios from 'axios';
import { Upload, AlertCircle, CheckCircle, Loader2, History, Shield } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      setResult(null);
      
      // Create preview
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result);
      };
      reader.readAsDataURL(selectedFile);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      setFile(droppedFile);
      setResult(null);
      
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result);
      };
      reader.readAsDataURL(droppedFile);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const analyzeMedia = async () => {
    if (!file) {
      toast.error('Please select a file first');
      return;
    }

    setAnalyzing(true);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await axios.post(`${API}/analyze`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setResult(response.data);
      toast.success('Analysis complete!');
    } catch (error) {
      console.error('Analysis error:', error);
      toast.error(error.response?.data?.detail || 'Analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await axios.get(`${API}/history`);
      setHistory(response.data);
      setShowHistory(true);
    } catch (error) {
      console.error('History fetch error:', error);
      toast.error('Failed to load history');
    }
  };

  const resetUpload = () => {
    setFile(null);
    setPreview(null);
    setResult(null);
  };

  return (
    <div className="App">
      <div className="min-h-screen bg-gradient-to-br from-purple-900 via-indigo-900 to-blue-900">
        {/* Header */}
        <header className="backdrop-blur-md bg-white/10 border-b border-white/20 sticky top-0 z-50">
          <div className="container mx-auto px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Shield className="w-8 h-8 text-purple-300" />
              <h1 className="text-2xl font-bold text-white" style={{ fontFamily: 'Work Sans, sans-serif' }}>
                Deepfake Detection Tool
              </h1>
            </div>
            <Button
              data-testid="history-button"
              onClick={fetchHistory}
              variant="outline"
              className="text-white border-white/30 hover:bg-white/10"
            >
              <History className="w-4 h-4 mr-2" />
              History
            </Button>
          </div>
        </header>

        {/* Main Content */}
        <main className="container mx-auto px-6 py-12">
          <div className="max-w-4xl mx-auto">
            {/* Hero Section */}
            <div className="text-center mb-12">
              <h2 className="text-5xl font-bold text-white mb-4" style={{ fontFamily: 'Work Sans, sans-serif' }}>
                AI-powered Media Authenticity Verification
              </h2>
              <p className="text-xl text-purple-200" style={{ fontFamily: 'Inter, sans-serif' }}>
                Upload images or videos to detect deepfakes and manipulated content
              </p>
            </div>

            {/* Upload Section */}
            <Card data-testid="upload-card" className="backdrop-blur-lg bg-white/10 border-white/20 p-8 mb-8">
              <h3 className="text-2xl font-semibold text-white mb-6 flex items-center gap-2">
                <Upload className="w-6 h-6" />
                Upload Media
              </h3>

              <div
                data-testid="upload-dropzone"
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                className="border-2 border-dashed border-purple-300/50 rounded-xl p-12 text-center hover:border-purple-300 transition-colors cursor-pointer bg-purple-900/20"
                onClick={() => document.getElementById('file-input').click()}
              >
                {!preview ? (
                  <div>
                    <div className="flex justify-center mb-4">
                      <div className="p-4 bg-purple-500/20 rounded-full">
                        <Upload className="w-12 h-12 text-purple-300" />
                      </div>
                    </div>
                    <p className="text-lg text-white mb-2">Click to upload or drag and drop</p>
                    <p className="text-sm text-purple-200">
                      Supports images and videos (PNG, JPG, JPEG, WEBP, MP4, MOV)
                    </p>
                  </div>
                ) : (
                  <div>
                    {file?.type.startsWith('image/') && (
                      <img src={preview} alt="Preview" className="max-h-64 mx-auto rounded-lg mb-4" />
                    )}
                    {file?.type.startsWith('video/') && (
                      <video src={preview} controls className="max-h-64 mx-auto rounded-lg mb-4" />
                    )}
                    <p className="text-white font-medium">{file?.name}</p>
                  </div>
                )}
              </div>

              <input
                id="file-input"
                data-testid="file-input"
                type="file"
                accept="image/png,image/jpeg,image/jpg,image/webp,video/mp4,video/mov"
                onChange={handleFileChange}
                className="hidden"
              />

              <div className="flex gap-4 mt-6">
                <Button
                  data-testid="analyze-button"
                  onClick={analyzeMedia}
                  disabled={!file || analyzing}
                  className="flex-1 bg-purple-600 hover:bg-purple-700 text-white font-semibold py-6 text-lg rounded-xl disabled:opacity-50"
                >
                  {analyzing ? (
                    <>
                      <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                      Analyzing...
                    </>
                  ) : (
                    'Analyze Media'
                  )}
                </Button>
                {file && (
                  <Button
                    data-testid="reset-button"
                    onClick={resetUpload}
                    variant="outline"
                    className="px-8 border-white/30 text-white hover:bg-white/10 rounded-xl"
                  >
                    Reset
                  </Button>
                )}
              </div>
            </Card>

            {/* Analysis Results */}
            {result && (
              <Card data-testid="analysis-results" className="backdrop-blur-lg bg-white/10 border-white/20 p-8">
                <h3 className="text-2xl font-semibold text-white mb-6">Analysis Results</h3>

                {/* Verdict Badge */}
                <div className="flex items-center justify-center mb-8">
                  {result.is_deepfake ? (
                    <div className="flex items-center gap-3 bg-red-500/20 border-2 border-red-500 rounded-full px-8 py-4">
                      <AlertCircle className="w-8 h-8 text-red-400" />
                      <span className="text-2xl font-bold text-red-400">DEEPFAKE DETECTED</span>
                    </div>
                  ) : (
                    <div className="flex items-center gap-3 bg-green-500/20 border-2 border-green-500 rounded-full px-8 py-4">
                      <CheckCircle className="w-8 h-8 text-green-400" />
                      <span className="text-2xl font-bold text-green-400">AUTHENTIC</span>
                    </div>
                  )}
                </div>

                {/* Confidence Score */}
                <div className="mb-6">
                  <div className="flex justify-between mb-2">
                    <span className="text-purple-200">Confidence Score</span>
                    <span className="text-white font-bold text-lg">{result.confidence_score}%</span>
                  </div>
                  <Progress value={result.confidence_score} className="h-3" />
                </div>

                {/* Detailed Analysis */}
                <div className="bg-purple-900/30 rounded-xl p-6">
                  <h4 className="text-lg font-semibold text-white mb-3">Detailed Analysis</h4>
                  <p className="text-purple-100 whitespace-pre-wrap leading-relaxed">{result.analysis}</p>
                </div>

                {/* Metadata */}
                <div className="grid grid-cols-2 gap-4 mt-6 text-sm">
                  <div>
                    <span className="text-purple-300">Filename:</span>
                    <p className="text-white font-medium">{result.filename}</p>
                  </div>
                  <div>
                    <span className="text-purple-300">File Type:</span>
                    <p className="text-white font-medium">{result.file_type}</p>
                  </div>
                </div>
              </Card>
            )}

            {/* History Modal */}
            {showHistory && (
              <div
                data-testid="history-modal"
                className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-6"
                onClick={() => setShowHistory(false)}
              >
                <Card
                  className="bg-gray-900 border-gray-700 max-w-4xl w-full max-h-[80vh] overflow-y-auto"
                  onClick={(e) => e.stopPropagation()}
                >
                  <div className="p-6">
                    <div className="flex items-center justify-between mb-6">
                      <h3 className="text-2xl font-semibold text-white">Analysis History</h3>
                      <Button
                        onClick={() => setShowHistory(false)}
                        variant="ghost"
                        className="text-gray-400 hover:text-white"
                      >
                        ✕
                      </Button>
                    </div>

                    <div className="space-y-4">
                      {history.length === 0 ? (
                        <p className="text-gray-400 text-center py-8">No analysis history yet</p>
                      ) : (
                        history.map((item) => (
                          <div
                            key={item.id}
                            className="bg-gray-800/50 rounded-lg p-4 border border-gray-700 hover:border-purple-500 transition-colors"
                          >
                            <div className="flex items-center justify-between mb-2">
                              <span className="text-white font-medium">{item.filename}</span>
                              {item.is_deepfake ? (
                                <span className="text-red-400 text-sm font-semibold">DEEPFAKE</span>
                              ) : (
                                <span className="text-green-400 text-sm font-semibold">AUTHENTIC</span>
                              )}
                            </div>
                            <div className="text-sm text-gray-400">
                              <span>Confidence: {item.confidence_score}%</span>
                              <span className="mx-2">•</span>
                              <span>{new Date(item.timestamp).toLocaleString()}</span>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </Card>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

export default App;