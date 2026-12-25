import React from 'react';
import ReactDOM from 'react-dom/client';
import 'house-ui/fonts.css';
import 'house-ui/tokens.css';
import 'house-ui/css/core.css';
import 'house-ui/css/story.css';
import 'house-ui/css/charts.css';
import '../house-kit/drawkit/drawkit.css';
import './styles.css';
import { App } from './App';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
