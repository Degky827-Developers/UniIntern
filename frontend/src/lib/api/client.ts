import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import { sessionStore } from '@/lib/storage';
import type { ApiError } from '@/types';

interface FastApiValidationItem {
  loc?: Array<string | number>;
  msg?: string;
}

interface ErrorEnvelope {
  code?: number;
  message?: string;
}

interface ErrorResponseBody {
  message?: string;
  detail?: string | FastApiValidationItem[];
  error?: ErrorEnvelope;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function extractFieldErrors(detail: FastApiValidationItem[]): Record<string, string[]> {
  const fieldErrors: Record<string, string[]> = {};

  for (const item of detail) {
    if (!item.msg) continue;
    const rawField = item.loc?.filter((part) => part !== 'body').join('.') || 'non_field';
    if (!fieldErrors[rawField]) {
      fieldErrors[rawField] = [];
    }
    fieldErrors[rawField].push(item.msg);
  }

  return fieldErrors;
}

export function normalizeApiError(error: unknown): ApiError {
  if (error instanceof AxiosError) {
    const status = error.response?.status ?? 0;
    const data = error.response?.data as ErrorResponseBody | undefined;

    if (isRecord(data)) {
      if (Array.isArray(data.detail)) {
        const fieldErrors = extractFieldErrors(data.detail);
        return {
          code: status,
          message: 'Validation failed',
          field_errors: Object.keys(fieldErrors).length > 0 ? fieldErrors : undefined,
        };
      }

      if (
        isRecord(data.error) &&
        typeof data.error.message === 'string' &&
        data.error.message.trim()
      ) {
        const code = typeof data.error.code === 'number' ? data.error.code : status;
        return { code, message: data.error.message };
      }

      if (typeof data.detail === 'string' && data.detail.trim()) {
        return { code: status, message: data.detail };
      }

      if (typeof data.message === 'string' && data.message.trim()) {
        return { code: status, message: data.message };
      }
    }

    if (status === 0) {
      return {
        code: 0,
        message: 'Network error. Check your connection and try again.',
      };
    }

    return {
      code: status,
      message: error.message || `Request failed with status ${status}`,
    };
  }

  if (error instanceof Error) {
    return { code: 0, message: error.message };
  }

  return { code: 0, message: 'An unexpected error occurred.' };
}

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15_000,
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = sessionStore.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    const normalized = normalizeApiError(error);

    if (normalized.code === 401) {
      sessionStore.clear();
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.assign('/login');
      }
    }

    return Promise.reject(normalized);
  },
);
