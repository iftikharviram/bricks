import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.brickerp.app',
  appName: 'Brick ERP',
  webDir: 'dist',
  android: {
    // The app is served from https://localhost but the ERP backend runs on
    // plain http://192.168.100.6:8000 (LAN). Without this the WebView blocks
    // every API call as mixed content and fetch() fails with "Failed to fetch".
    allowMixedContent: true
  }
};

export default config;
