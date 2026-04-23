import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000",
});

export const uploadDocument = async (file, onUploadProgress) => {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await api.post("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress,
  });
  return data;
};

export const uploadBatch = async (files, onUploadProgress) => {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  const { data } = await api.post("/batch", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress,
  });
  return data;
};

export const fetchBatchJob = async (jobId) => {
  const { data } = await api.get(`/batch/${jobId}`);
  return data;
};

export const fetchResult = async (id) => {
  const { data } = await api.get(`/results/${id}`);
  return data;
};

export const downloadReportUrl = (id) => `${api.defaults.baseURL}/report/${id}`;

export default api;
