import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';

function loadApiBaseUrl() {
  if (process.env.VITE_API_BASE_URL) {
    return process.env.VITE_API_BASE_URL;
  }

  const envPath = path.resolve(import.meta.dirname, '../.env');
  if (existsSync(envPath)) {
    const content = readFileSync(envPath, 'utf8');
    const match = content.match(/^VITE_API_BASE_URL=(.+)$/m);
    if (match?.[1]) {
      return match[1].trim().replace(/^["']|["']$/g, '');
    }
  }

  return 'http://localhost:8001';
}

const baseUrl = loadApiBaseUrl().replace(/\/+$/, '');
const specUrl = `${baseUrl}/openapi.json`;
const outputPath = path.resolve(import.meta.dirname, '../src/lib/api/schema.ts');

async function main() {
  try {
    const response = await fetch(specUrl, { signal: AbortSignal.timeout(5000) });
    if (!response.ok) {
      console.error(
        `Failed to fetch OpenAPI spec from ${specUrl} (HTTP ${response.status}). Is the FastAPI backend running?`,
      );
      process.exit(1);
    }
  } catch {
    console.error(
      `Could not connect to FastAPI backend at ${specUrl}.\nMake sure the backend is running or set VITE_API_BASE_URL, then re-run "npm run generate:api".`,
    );
    process.exit(1);
  }

  const binName = process.platform === 'win32' ? 'openapi-typescript.cmd' : 'openapi-typescript';
  const binPath = path.resolve(import.meta.dirname, '../node_modules/.bin', binName);

  execFileSync(binPath, [specUrl, '-o', outputPath], { stdio: 'inherit' });
  console.log(`Generated OpenAPI types at ${outputPath}`);
}

main();
