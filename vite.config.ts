import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// 优先读取 GitHub Actions 注入的 VITE_BASE_PATH（例如 '/Ausbildung-BME-Hub/'），
// 本地或任意子目录部署时默认降级为相对路径 './'，100% 兼容 GitHub Pages 子路径与根路径部署。
export default defineConfig({
  base: process.env.VITE_BASE_PATH || './',
  plugins: [react()],
  build: {
    outDir: 'dist',
    sourcemap: false,
    target: 'es2020',
  },
});
