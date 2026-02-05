# Getting Started with the React Frontend

## What We've Built

✅ **Complete React + TypeScript project structure**
✅ **Type-safe state management with Zustand**
✅ **API client configured for Django backend**
✅ **Routing with React Router**
✅ **Shared UI components library**
✅ **Responsive layout with Tailwind CSS**
✅ **Build system with Vite**

## Quick Start

### 1. Start the Development Server

```bash
cd frontend
npm run dev
```

Visit: `http://localhost:3000`

### 2. What You'll See

- **Dashboard** - Landing page with tool cards
- **SEC Analysis** - Placeholder for analytical tool (ready to build components)
- **Sidebar Navigation** - Navigate between tools
- **Toast Notifications** - Working toast system

### 3. Open the App in Your Browser

The app is now running with:
- ✅ Hot module reload (changes update instantly)
- ✅ TypeScript compilation
- ✅ Tailwind CSS styling
- ✅ Router navigation working

## Project Status

### ✅ Completed

- [x] Project setup and configuration
- [x] TypeScript types for Django models
- [x] Zustand stores (Platform & Analytical)
- [x] API client with CSRF handling
- [x] Basic UI components (Button, Spinner, Toast, Layout)
- [x] Routing structure
- [x] Dashboard page
- [x] Build pipeline

### 🚧 Next: Build SEC Analysis Components

Now that the foundation is ready, the next steps are:

1. **Plotly Chart Component** - Wrapper for Plotly.js
2. **SEC Plot Component** - Multi-channel, multi-mode plotting
3. **Results Table** - Using TanStack Table
4. **Settings Panel** - Plot configuration UI
5. **Report Creation** - Sample selection and grouping

## Key Files to Know

### Entry Point
```
src/main.tsx          → App entry point
src/App.tsx           → Root component with routes
```

### State Management
```
src/stores/platformStore.ts    → Global platform state
src/stores/analyticalStore.ts  → SEC tool state
```

### API Layer
```
src/api/client.ts        → Axios instance with CSRF
src/api/analytical.ts    → SEC API endpoints
```

### Components
```
src/components/shared/Layout/AppLayout.tsx   → Main layout
src/components/shared/Layout/Sidebar.tsx     → Navigation
src/pages/Dashboard.tsx                      → Landing page
src/pages/AnalyticalPage.tsx                 → SEC tool page
```

### Types
```
src/types/models.ts     → Django model types
src/types/api.ts        → API request/response types
src/types/common.ts     → Shared utility types
```

## How to Use the State Stores

### Platform Store (Global State)

```typescript
import { usePlatformStore } from '@stores/platformStore';

function MyComponent() {
  // Subscribe to specific state
  const currentProject = usePlatformStore(state => state.currentProject);
  const addToast = usePlatformStore(state => state.addToast);

  // Show a success message
  addToast({
    type: 'success',
    title: 'Success!',
    message: 'Operation completed',
  });
}
```

### Analytical Store (SEC Tool State)

```typescript
import { useAnalyticalStore } from '@stores/analyticalStore';

function SECComponent() {
  // Load a report
  const loadReport = useAnalyticalStore(state => state.loadReport);
  const samples = useAnalyticalStore(state => state.samples);
  const loading = useAnalyticalStore(state => state.loadingStates.uv280);

  useEffect(() => {
    loadReport(123);
  }, []);

  if (loading) return <LoadingSpinner />;

  return <div>{samples.length} samples loaded</div>;
}
```

## Making API Calls

```typescript
import { analyticalAPI } from '../api/analytical';

// List all reports
const reports = await analyticalAPI.listReports();

// Get specific report
const report = await analyticalAPI.getReport(123);

// Create new report
const newReport = await analyticalAPI.createReport({
  report_name: "My Report",
  project_id: "FB",
  user_initials: "CD",
  sample_data: [...],
});
```

## Creating New Components

### Basic Component Template

```typescript
// src/components/analytical/MyComponent.tsx
import React from 'react';

interface MyComponentProps {
  title: string;
  data: any[];
  onUpdate: (value: any) => void;
}

export const MyComponent: React.FC<MyComponentProps> = ({
  title,
  data,
  onUpdate
}) => {
  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-4">{title}</h2>
      {/* Component content */}
    </div>
  );
};
```

### Component with Store

```typescript
import React from 'react';
import { useAnalyticalStore } from '@stores/analyticalStore';
import { LoadingSpinner } from '@components/shared/UI/LoadingSpinner';

export const SECResults: React.FC = () => {
  const analysisResults = useAnalyticalStore(state => state.analysisResults);
  const loading = useAnalyticalStore(state => state.loadingStates.peaks);

  if (loading) return <LoadingSpinner />;

  return (
    <div>
      {Object.values(analysisResults).map(result => (
        <div key={result.unified_key_metadata}>
          {result.sample_name}: {result.main_percent.toFixed(2)}% Main
        </div>
      ))}
    </div>
  );
};
```

## Tailwind CSS Usage

### Common Patterns

```typescript
// Card
<div className="bg-white rounded-lg shadow p-6">

// Button (or use the Button component)
<button className="px-4 py-2 bg-primary-600 text-white rounded hover:bg-primary-700">

// Grid layout
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">

// Flexbox
<div className="flex items-center justify-between">

// Spacing
<div className="mt-4 mb-6 px-4">  // margin-top, margin-bottom, padding-x
```

## Development Workflow

### 1. Start Both Servers

**Terminal 1 - Django Backend:**
```bash
python manage.py runserver
```

**Terminal 2 - React Frontend:**
```bash
cd frontend
npm run dev
```

### 2. Make Changes

Edit files in `src/` and see changes instantly in browser.

### 3. Check Types

```bash
npm run type-check
```

### 4. Build for Production

```bash
npm run build
```

## Common Tasks

### Add a New Page

1. Create page component:
```typescript
// src/pages/NewToolPage.tsx
export const NewToolPage: React.FC = () => {
  return <div>New Tool</div>;
};
```

2. Add route in `App.tsx`:
```typescript
<Route path="/new-tool" element={<NewToolPage />} />
```

3. Add to sidebar in `Sidebar.tsx`:
```typescript
{ name: 'New Tool', href: '/new-tool', icon: '🔧' }
```

### Add a New API Endpoint

1. Add to API client:
```typescript
// src/api/analytical.ts
export const analyticalAPI = {
  // ... existing methods

  myNewEndpoint: async (payload: any): Promise<any> => {
    const response = await apiClient.post('/analytical/new-endpoint/', payload);
    return response.data;
  },
};
```

2. Use in component:
```typescript
import { analyticalAPI } from '../api/analytical';

const data = await analyticalAPI.myNewEndpoint({ foo: 'bar' });
```

### Add State to Store

1. Update store interface:
```typescript
interface AnalyticalStore {
  // ... existing state
  myNewData: any[];

  // ... existing actions
  loadMyNewData: () => Promise<void>;
}
```

2. Implement in store:
```typescript
export const useAnalyticalStore = create<AnalyticalStore>()(
  devtools((set, get) => ({
    // ... existing state
    myNewData: [],

    // ... existing actions
    loadMyNewData: async () => {
      const data = await analyticalAPI.myNewEndpoint();
      set({ myNewData: data });
    },
  }))
);
```

3. Use in component:
```typescript
const myNewData = useAnalyticalStore(state => state.myNewData);
const loadMyNewData = useAnalyticalStore(state => state.loadMyNewData);
```

## Debugging

### React DevTools

Install React DevTools browser extension to inspect:
- Component tree
- Props and state
- Performance

### Zustand DevTools

Zustand stores integrate with Redux DevTools:
- Install Redux DevTools extension
- See all store actions and state changes
- Time-travel debugging

### Console Logging

Stores already log actions in development:
```
[SEC Store] Loading report 123
[SEC Store] Report loaded successfully
```

## Next Steps: Building SEC Components

Ready to build? Start with:

1. **Plotly Chart Wrapper** - Create reusable Plotly component
2. **SEC Plot** - Implement multi-mode plotting
3. **Settings Panel** - Build the UI for plot settings
4. **Results Table** - Show HMW/Main/LMW percentages

Each component will:
- Use TypeScript for type safety
- Connect to Zustand stores for state
- Use Tailwind for styling
- Be fully reusable across the platform

## Questions?

Check out:
- `README.md` - Full documentation
- `src/types/` - See all available types
- `src/stores/` - See store structure
- `src/components/shared/` - Reusable components

The foundation is solid - now let's build the analytical tools! 🚀
