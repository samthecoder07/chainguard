import { useMemo } from "react";
import { useDropzone } from "react-dropzone";

const ACCEPTED_TYPES = {
  "application/pdf": [".pdf"],
  "image/jpeg": [".jpg", ".jpeg"],
  "image/png": [".png"],
};

export default function UploadPanel({
  files,
  mode,
  onFilesSelected,
  onModeChange,
  onAnalyze,
  loading,
  progress,
  statusText,
  batchMetrics,
}) {
  const previewItems = useMemo(
    () =>
      files.map((file) => ({
        name: file.name,
        type: file.type,
        preview: file.type.startsWith("image/") ? URL.createObjectURL(file) : null,
      })),
    [files],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: ACCEPTED_TYPES,
    multiple: true,
    onDrop: onFilesSelected,
  });

  return (
    <section className="panel upload-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Intake</p>
          <h2>Upload Claim Documents</h2>
        </div>
        <div className="segmented-control">
          <button className={mode === "single" ? "active" : ""} onClick={() => onModeChange("single")} type="button">
            Single
          </button>
          <button className={mode === "batch" ? "active" : ""} onClick={() => onModeChange("batch")} type="button">
            Batch
          </button>
        </div>
      </div>

      <div {...getRootProps()} className={`dropzone ${isDragActive ? "drag-active" : ""}`}>
        <input {...getInputProps()} />
        <p>Drop claim files for forensic review</p>
        <span>
          {mode === "batch"
            ? "Upload the batch files to be analyzed in this session."
            : "Select one file for a full single-document analysis"}
        </span>
      </div>

      {previewItems.length > 0 && (
        <div className="preview-grid">
          {previewItems.map((item) => (
            <article key={item.name} className="preview-card">
              <div className="preview-media">
                {item.preview ? <img src={item.preview} alt={item.name} /> : <div className="pdf-placeholder">PDF</div>}
              </div>
              <p>{item.name}</p>
            </article>
          ))}
        </div>
      )}

      <div className="intake-notes">
        <div className="intake-note">
          <strong>{mode === "batch" ? files.length : Math.min(files.length, 1)}</strong>
          <span>{mode === "batch" ? "files queued" : "file queued"}</span>
        </div>
        <div className="intake-note">
          <strong>{mode === "batch" ? "Batch" : "Single"}</strong>
          <span>analysis mode</span>
        </div>
        <div className="intake-note">
          <strong>{mode === "batch" ? batchMetrics.processed : loading ? "Running" : "Ready"}</strong>
          <span>{mode === "batch" ? "files processed" : "pipeline status"}</span>
        </div>
        <div className="intake-note">
          <strong>{mode === "batch" ? batchMetrics.remaining : `${progress}%`}</strong>
          <span>{mode === "batch" ? "files remaining" : "progress"}</span>
        </div>
      </div>

      <div className="progress-panel">
        <div className="progress-header">
          <span>{statusText}</span>
          <span>{progress}%</span>
        </div>
        <div className="progress-track">
          <div className="progress-bar" style={{ width: `${progress}%` }} />
        </div>
      </div>

      <button
        className="primary-button"
        type="button"
        onClick={onAnalyze}
        disabled={loading || files.length === 0}
      >
        {mode === "batch" ? "Run Batch Analysis" : "Analyze Document"}
      </button>
    </section>
  );
}
