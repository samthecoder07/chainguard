import { useEffect, useState } from "react";
import BatchResults from "./components/BatchResults";
import ResultsDashboard from "./components/ResultsDashboard";
import UploadPanel from "./components/UploadPanel";
import { fetchBatchJob, uploadBatch, uploadDocument } from "./services/api";

export default function App() {
  const [showIntro, setShowIntro] = useState(true);
  const [files, setFiles] = useState([]);
  const [mode, setMode] = useState("single");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [activeResult, setActiveResult] = useState(null);
  const [batchResults, setBatchResults] = useState([]);
  const [batchJobId, setBatchJobId] = useState(null);
  const [batchMetrics, setBatchMetrics] = useState({ total: 0, processed: 0, remaining: 0, currentFile: null });
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(() => setShowIntro(false), 3000);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!loading) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      setProgress((current) => {
        if (current >= 92) {
          return current;
        }
        const increment = current < 20 ? 6 : current < 55 ? 4 : 2;
        return Math.min(92, current + increment);
      });
    }, 900);
    return () => window.clearInterval(timer);
  }, [loading]);

  useEffect(() => {
    if (!batchJobId) {
      return undefined;
    }
    const poll = window.setInterval(async () => {
      try {
        const job = await fetchBatchJob(batchJobId);
        setBatchMetrics({
          total: job.total_files,
          processed: job.processed_files,
          remaining: job.remaining_files,
          currentFile: job.current_file,
        });
        if (job.total_files > 0) {
          const computed = Math.min(99, 15 + Math.round((job.processed_files / job.total_files) * 85));
          setProgress((current) => Math.max(current, computed));
        }
        if (job.status === "completed") {
          window.clearInterval(poll);
          setBatchResults(job.results || []);
          setActiveResult(job.results?.[0] || null);
          setBatchJobId(null);
          setLoading(false);
          setProgress(100);
        }
      } catch (pollError) {
        window.clearInterval(poll);
        setBatchJobId(null);
        setLoading(false);
        setProgress(0);
        setError(pollError?.response?.data?.detail || "Batch status could not be retrieved.");
      }
    }, 1200);
    return () => window.clearInterval(poll);
  }, [batchJobId]);

  if (showIntro) {
    return (
      <div className="splash-shell">
        <div className="intro-mark">
          <p className="intro-kicker">Forensic Review Platform</p>
          <span>Chainguard</span>
          <p className="intro-subtitle">Claim integrity screening for medical document review</p>
        </div>
      </div>
    );
  }

  const handleFilesSelected = (acceptedFiles) => {
    const nextFiles = mode === "single" ? acceptedFiles.slice(0, 1) : acceptedFiles;
    setFiles(nextFiles);
    setBatchMetrics({ total: nextFiles.length, processed: 0, remaining: nextFiles.length, currentFile: null });
  };

  const handleAnalyze = async () => {
    if (mode === "batch" && files.length === 0) {
      setError("Upload files to run batch analysis.");
      return;
    }
    setLoading(true);
    setProgress(8);
    setError("");
    try {
      const onUploadProgress = (event) => {
        const nextProgress = Math.min(55, Math.round((event.loaded / Math.max(event.total || 1, 1)) * 100));
        setProgress((current) => Math.max(current, nextProgress));
      };
      if (mode === "batch") {
        setBatchResults([]);
        setActiveResult(null);
        setBatchMetrics({ total: files.length, processed: 0, remaining: files.length, currentFile: null });
        const job = await uploadBatch(files, onUploadProgress);
        setBatchJobId(job.id);
      } else {
        if (files.length === 0) {
          setLoading(false);
          return;
        }
        const result = await uploadDocument(files[0], onUploadProgress);
        setActiveResult(result);
        setBatchResults([]);
      }
      if (mode !== "batch") {
        setProgress(100);
      }
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Analysis failed. Check backend status and try again.");
      setProgress(0);
    } finally {
      if (mode !== "batch") {
        setLoading(false);
      }
    }
  };

  const statusText = loading
    ? mode === "batch"
      ? batchJobId
        ? `Checking original or fake | Processed ${batchMetrics.processed} of ${batchMetrics.total} files${batchMetrics.currentFile ? ` | ${batchMetrics.currentFile}` : ""}`
        : "Uploading files and preparing original or fake analysis"
      : "Checking whether the document is original or fake"
    : "Ready for analysis";

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">PS3 Prototype</p>
          <h1>Document Forgery & DeepFake Detection System</h1>
          <p className="hero-copy">
            Analyze medical claim documents with a ten-stage forensic pipeline, annotated evidence regions,
            and exportable investigation reports.
          </p>
        </div>
        <div className="hero-stats">
          <div className="hero-stat">
            <strong>{batchResults.length || (activeResult ? 1 : 0)}</strong>
            <span>Cases reviewed</span>
          </div>
          <div className="hero-stat">
            <strong>{activeResult?.bounding_boxes?.length || 0}</strong>
            <span>Evidence regions</span>
          </div>
          <div className="hero-stat">
            <strong>{activeResult?.risk_score || "Idle"}</strong>
            <span>Current status</span>
          </div>
        </div>
      </header>

      {error ? <div className="error-banner">{error}</div> : null}

      <main className="layout">
        <UploadPanel
          files={files}
          mode={mode}
          onFilesSelected={handleFilesSelected}
          onModeChange={setMode}
          onAnalyze={handleAnalyze}
          loading={loading}
          progress={progress}
          statusText={statusText}
          batchMetrics={batchMetrics}
        />
        <ResultsDashboard result={activeResult} />
        {batchResults.length > 0 ? <BatchResults results={batchResults} onSelect={setActiveResult} /> : null}
      </main>
    </div>
  );
}
