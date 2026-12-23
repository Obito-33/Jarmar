/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_MODX_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
