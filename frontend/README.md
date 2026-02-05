# Analytical Platform - React Frontend

A modern React + TypeScript frontend for the multi-tool analytical platform.

## Tech Stack

- **React 18** - UI framework
- **TypeScript** - Type safety and better developer experience
- **Vite** - Fast build tool and dev server
- **Zustand** - Lightweight state management
- **React Router** - Client-side routing
- **TanStack Table** - Powerful table library
- **Plotly.js** - Interactive scientific charts
- **Tailwind CSS** - Utility-first CSS framework
- **Axios** - HTTP client

## Project Structure

```
frontend/
├── src/
│   ├── api/              # API clients for backend communication
│   ├── components/       # React components
│   │   ├── shared/       # Reusable components across all tools
│   │   ├── analytical/   # SEC analysis components
│   │   └── ...
│   ├── hooks/            # Custom React hooks
│   ├── pages/            # Top-level page components
│   ├── stores/           # Zustand state stores
│   ├── styles/           # Global CSS
│   ├── types/            # TypeScript type definitions
│   ├── utils/            # Utility functions
│   ├── App.tsx           # Root app component
│   └── main.tsx          # Entry point
├── public/               # Static assets
├── package.json          # Dependencies
├── tsconfig.json         # TypeScript configuration
├── vite.config.ts        # Vite configuration
└── tailwind.config.js    # Tailwind CSS configuration
```

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Django backend running on `http://localhost:8000`

### Installation

```bash
cd frontend
npm install
```

### Development

Start the development server with hot reload:

```bash
npm run dev
```

The app will be available at `http://localhost:3000`

### Building for Production

```bash
npm run build
```

Build output will be in the `dist/` directory.

### Type Checking

Run TypeScript type checking:

```bash
npm run type-check
```

### Linting

```bash
npm run lint
```

## State Management

The app uses **Zustand** for state management with multiple stores:

### Platform Store (`stores/platformStore.ts`)
- Global platform state (user, current project, theme, etc.)
- Toast notifications
- Recent activity tracking

### Analytical Store (`stores/analyticalStore.ts`)
- SEC analysis tool state
- Report data, time series, peak data
- Plot settings and UI state
- Analysis results

### Adding a New Store

```typescript
import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';

interface MyStore {
  data: any;
  loading: boolean;
  fetchData: () => Promise<void>;
}

export const useMyStore = create<MyStore>()(
  devtools(
    persist(
      (set, get) => ({
        data: null,
        loading: false,
        fetchData: async () => {
          set({ loading: true });
          // Fetch logic
          set({ loading: false });
        },
      }),
      { name: 'my-storage' }
    )
  )
);
```

## API Integration

API clients are in `src/api/`:

```typescript
// Example API call
import { analyticalAPI } from '@/api/analytical';

const report = await analyticalAPI.getReport(123);
```

The API client automatically:
- Adds CSRF tokens to requests
- Proxies requests to Django backend
- Handles common errors

## Type Definitions

Types are defined in `src/types/`:

- `models.ts` - Django model types
- `api.ts` - API request/response types
- `common.ts` - Shared utility types

## Components

### Shared Components

Reusable components in `components/shared/`:

- **Layout** - `AppLayout`, `Sidebar`
- **UI** - `Button`, `LoadingSpinner`, `Toast`
- **DataDisplay** - `PlotlyChart`, `DataTable` (coming soon)
- **Forms** - Form components (coming soon)

### Tool-Specific Components

Each analytical tool has its own component directory:

- `components/analytical/` - SEC analysis components
- `components/plasmaStability/` - Plasma stability (coming soon)
- etc.

## Adding a New Tool

1. **Create store** in `stores/myToolStore.ts`
2. **Create API client** in `api/myTool.ts`
3. **Create components** in `components/myTool/`
4. **Create page** in `pages/MyToolPage.tsx`
5. **Add route** in `App.tsx`
6. **Add nav item** in `components/shared/Layout/Sidebar.tsx`

## Environment Variables

Create `.env` file for environment-specific configuration:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Access in code:

```typescript
const apiUrl = import.meta.env.VITE_API_BASE_URL;
```

## Styling

Uses **Tailwind CSS** for styling. Customize in `tailwind.config.js`.

### Custom Colors

Primary color palette defined in Tailwind config:

```javascript
colors: {
  primary: {
    500: '#0ea5e9',  // Main brand color
    600: '#0284c7',  // Darker shade
    // ...
  }
}
```

### Global Styles

Global CSS in `src/styles/index.css`.

## TypeScript Tips

### Path Aliases

Configured in `tsconfig.json` and `vite.config.ts`:

```typescript
import { Button } from '@components/shared/UI/Button';
import { useAnalyticalStore } from '@stores/analyticalStore';
import { analyticalAPI } from '@api/analytical';
```

Instead of:

```typescript
import { Button } from '../../../components/shared/UI/Button';
```

### Type Safety

Always define types for:
- Component props
- Store state and actions
- API requests/responses
- Utility functions

Example:

```typescript
interface MyComponentProps {
  title: string;
  count: number;
  onUpdate: (value: number) => void;
}

const MyComponent: React.FC<MyComponentProps> = ({ title, count, onUpdate }) => {
  // Component logic
};
```

## Next Steps

The base React app is now set up! Next steps:

1. **Build SEC Analysis Components**
   - Plotly chart wrapper
   - Results table with TanStack Table
   - Settings panel
   - Report creation interface

2. **Add More Tools**
   - Plasma Stability
   - DN Assignment
   - PD Samples

3. **Advanced Features**
   - Excel/PPT export
   - Advanced filtering
   - Cross-tool linking
   - Global search

## Troubleshooting

### Port Already in Use

If port 3000 is in use, change it in `vite.config.ts`:

```typescript
server: {
  port: 3001,
}
```

### CORS Issues

Make sure Django backend allows CORS from `http://localhost:3000`.

Add to Django settings:

```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
]
```

### Build Errors

Clear node_modules and reinstall:

```bash
rm -rf node_modules
npm install
```

## Resources

- [React Documentation](https://react.dev)
- [TypeScript Handbook](https://www.typescriptlang.org/docs/)
- [Zustand](https://github.com/pmndrs/zustand)
- [Vite](https://vitejs.dev)
- [Tailwind CSS](https://tailwindcss.com)
- [Plotly.js](https://plotly.com/javascript/)
