# AI Context: Biashara Web Admin Interface
**Next.js 15 | TypeScript | Shadcn/UI | Multi-tenant SaaS Dashboard**

---

## 🎯 Project Overview

Biashara One Admin is the **web-based management interface** for the Biashara platform. It's a multi-tenant SaaS dashboard where:
- **System Admins** manage the platform (tenants, users, billing)
- **Tenant Owners** manage their boutique/retail business (inventory, sales, customers)
- **Staff** use role-specific views (sales staff, warehouse workers, managers)

**Target Users**: Business owners, store managers, inventory specialists  
**Core Purpose**: Centralized control over retail operations (products, orders, customers, reports)

---

## 🏗 Architecture & Design Philosophy

### Multi-Tenancy Strategy
```
Browser Request
  ↓
Zustand useAuthStore & useTenantStore (extract JWT + tenant_id)
  ↓
Axios Interceptor (inject Authorization & X-Tenant-ID headers)
  ↓
Backend API (receives scoped request, filters by tenant)
  ↓
Response (only current tenant's data returned)
```

**Key**: Every data fetch must include the tenant context. The backend enforces isolation; the frontend ensures proper scoping.

### Vertical Feature Slicing
Instead of organizing by "components," "pages," "hooks", we organize by **business features**:

```
src/features/
├── auth/              # Login, logout, token refresh
├── inventory/         # Products, categories, stock levels, SKU management
├── sales/             # Orders, invoices, line items, POS
├── customers/         # Customer profiles, segments, purchase history
├── reports/           # Analytics, dashboards, exports
├── billing/           # Subscriptions, invoices, payment history
├── settings/          # Tenant settings, user management, roles
└── shared/            # Shared utilities, hooks, components
```

Each feature is self-contained: pages, components, hooks, API calls, types, tests.

### Data Flow Architecture
```
Page (src/app/[locale]/dashboard/products/page.tsx)
  ↓
useProductsQuery() (custom hook, calls API)
  ↓
Axios instance (interceptor adds auth + tenant headers)
  ↓
Backend /api/v1/products/ (returns paginated, tenant-filtered results)
  ↓
TanStack Query (caches, refetches, optimistic updates)
  ↓
Zustand store (if complex state needed, e.g., sorting, filtering)
  ↓
UI Component (renders with data)
```

---

## 🛠 Tech Stack & Dependencies

### Core Framework
- **Next.js 15** (App Router, SSR/SSG where beneficial)
- **TypeScript** (strict mode, no `any` without justification)
- **React 19** (hooks, suspense, transitions)

### State Management
- **TanStack Query (React Query)** for server state (data from API)
  - Handles: caching, revalidation, pagination, optimistic updates
  - Installed via npm: `@tanstack/react-query`
  
- **Zustand** for client state (UI state, auth, tenant context)
  - Installed via npm: `zustand`
  - Stores: `useAuthStore`, `useTenantStore`, `useFilterStore` (per feature)

### UI & Styling
- **shadcn/ui** (component library built on Radix UI)
  - Pre-configured in `components.json`
  - Usage: `npx shadcn-ui@latest add button` to add components
  
- **Tailwind CSS** (utility-first styling)
  - Config: `tailwind.config.ts`
  - Custom colors/spacing in `:root` CSS variables for theming
  
- **Framer Motion** (smooth animations, transitions)
  - Used for modals, toasts, skeleton loaders, transitions

### Forms & Validation
- **React Hook Form** (performant, minimal re-renders)
  - Integrates seamlessly with shadcn/ui inputs
  
- **Zod** (TypeScript-first schema validation)
  - Validates form inputs + API responses
  - Example: `const userSchema = z.object({ email: z.string().email() })`

### HTTP Client & API
- **Axios** (pre-configured in `src/api/axios.ts`)
  - Interceptors for JWT + tenant scoping
  - Error handling (toast notifications on 4xx/5xx)
  - Request/response transformation

### Internationalization (i18n)
- **next-intl** (Next.js-native i18n)
  - Config: `src/i18n/routing.ts`
  - Message files: `messages/{en.json, fr.json, sw.json}`
  - Usage: `useTranslations()` hook
  - Supports: **en** (English), **fr** (French), **sw** (Swahili), **ln** (Lingala)

### Development Tools
- **ESLint** (`eslint.config.mjs`) - code quality
- **TypeScript strict mode** - type safety
- **Prettier** (via ESLint) - code formatting
- **Jest** (if unit testing) or **Vitest**

---

## 📁 Project Structure

```
biashara_frontend/
├── .agents/
│   └── rules/                      # AI agent guidelines (shadcn, frontend design, etc.)
├── src/
│   ├── app/                        # Next.js app router
│   │   ├── [locale]/               # Dynamic i18n routes (en, fr, sw)
│   │   │   ├── auth/
│   │   │   │   └── login/          # Login page
│   │   │   ├── dashboard/          # Protected routes
│   │   │   │   ├── layout.tsx      # Dashboard layout (sidebar, header)
│   │   │   │   ├── page.tsx        # Dashboard home
│   │   │   │   ├── inventory/      # Inventory feature routes
│   │   │   │   │   ├── page.tsx    # Products list
│   │   │   │   │   ├── [id]/page.tsx # Product detail
│   │   │   │   │   └── create/page.tsx # Create product
│   │   │   │   ├── sales/          # Sales feature routes
│   │   │   │   ├── customers/      # Customers feature routes
│   │   │   │   ├── reports/        # Reports & analytics
│   │   │   │   ├── billing/        # Billing & subscriptions
│   │   │   │   └── settings/       # Tenant settings
│   │   │   └── layout.tsx          # Root layout (auth check, providers)
│   │   └── globals.css             # Global Tailwind styles
│   ├── api/
│   │   └── axios.ts                # Pre-configured axios instance with interceptors
│   ├── components/
│   │   ├── ui/                     # shadcn/ui components (button, card, input, etc.)
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── form.tsx            # React Hook Form integration
│   │   │   └── ... (other shadcn components)
│   │   └── common/                 # Reusable components
│   │       ├── Sidebar.tsx         # App navigation sidebar
│   │       ├── Header.tsx          # Top bar (user menu, tenant switcher)
│   │       ├── Breadcrumb.tsx      # Navigation breadcrumbs
│   │       ├── DataTable.tsx       # Reusable data table (with sorting, filtering)
│   │       └── LoadingSpinner.tsx
│   ├── features/                   # Feature modules (vertical slicing)
│   │   ├── auth/
│   │   │   ├── api/
│   │   │   │   └── useLogin.ts     # Custom hook for login mutation
│   │   │   ├── components/
│   │   │   │   └── LoginForm.tsx
│   │   │   ├── stores/
│   │   │   │   └── useAuthStore.ts # Zustand auth store
│   │   │   ├── types/
│   │   │   │   └── auth.ts
│   │   │   └── utils/
│   │   │       └── token.ts        # JWT helpers
│   │   ├── inventory/
│   │   │   ├── api/
│   │   │   │   ├── useProducts.ts  # TanStack Query hooks
│   │   │   │   ├── useCreateProduct.ts
│   │   │   │   └── useUpdateProduct.ts
│   │   │   ├── components/
│   │   │   │   ├── ProductsList.tsx
│   │   │   │   ├── ProductForm.tsx
│   │   │   │   └── SKUManagement.tsx
│   │   │   ├── stores/
│   │   │   │   └── useInventoryFilter.ts
│   │   │   ├── types/
│   │   │   │   └── product.ts
│   │   │   └── validations/
│   │   │       └── productSchema.ts
│   │   ├── sales/
│   │   │   ├── api/
│   │   │   │   ├── useOrders.ts
│   │   │   │   └── useCreateOrder.ts
│   │   │   ├── components/
│   │   │   │   ├── OrdersList.tsx
│   │   │   │   ├── OrderForm.tsx
│   │   │   │   └── InvoiceViewer.tsx
│   │   │   ├── types/
│   │   │   └── validations/
│   │   ├── customers/
│   │   ├── reports/
│   │   ├── billing/
│   │   ├── settings/
│   │   └── shared/
│   │       ├── api/
│   │       │   └── useApi.ts       # Base API hook
│   │       ├── components/
│   │       │   └── ConfirmDialog.tsx
│   │       ├── hooks/
│   │       │   ├── useDebounce.ts
│   │       │   ├── useLocalStorage.ts
│   │       │   └── useMediaQuery.ts
│   │       ├── types/
│   │       │   ├── common.ts       # Pagination, sorting, filtering types
│   │       │   └── api.ts          # API response types
│   │       └── utils/
│   │           ├── format.ts       # Number, date, currency formatters
│   │           └── validators.ts   # Common validation functions
│   ├── hooks/                      # Global custom hooks
│   │   ├── useTenant.ts            # Access current tenant
│   │   ├── useUser.ts              # Access current user
│   │   └── useToast.ts             # Toast notifications
│   ├── i18n/
│   │   ├── request.ts              # Server-side i18n
│   │   └── routing.ts              # i18n routing config
│   ├── lib/
│   │   ├── utils.ts                # cn() for Tailwind classes, general utils
│   │   └── constants.ts            # Enums, constants, configuration
│   ├── providers/
│   │   ├── QueryProvider.tsx       # TanStack Query provider
│   │   └── I18nProvider.tsx        # i18n provider (if needed)
│   ├── store/
│   │   ├── useAuthStore.ts         # Auth state (token, user, login/logout)
│   │   └── useTenantStore.ts       # Tenant context (current tenant, settings)
│   └── types/
│       ├── auth.ts                 # Auth-related types
│       ├── tenant.ts               # Tenant types
│       ├── api.ts                  # API response/request types
│       └── index.ts                # Re-exports
├── messages/
│   ├── en.json                     # English translations
│   ├── fr.json                     # French translations
│   └── sw.json                     # Swahili translations
├── public/                         # Static assets
│   ├── icons/
│   ├── images/
│   └── logos/
├── .github/
│   └── workflows/
│       └── ci.yml                  # CI/CD pipeline
├── compose/
│   └── local/nextjs/               # Docker setup (local dev)
├── next.config.ts
├── tailwind.config.ts
├── tsconfig.json
├── components.json                 # shadcn/ui configuration
├── package.json
├── eslint.config.mjs
├── postcss.config.mjs
├── justfile                        # Development tasks (just lint, just dev, etc.)
└── README.md
```

---

## 🔑 Core Concepts & Patterns

### 1. State Management Layers

#### Zustand Stores (Persistent Client State)
```typescript
// src/store/useAuthStore.ts
import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthStore {
  token: string | null;
  user: User | null;
  login: (token: string, user: User) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      login: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
    }),
    { name: "auth-storage" }
  )
);
```

#### TanStack Query (Server State)
```typescript
// src/features/inventory/api/useProducts.ts
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/axios";

export const useProducts = (page = 1, limit = 20) => {
  return useQuery({
    queryKey: ["products", page, limit],
    queryFn: async () => {
      const { data } = await apiClient.get("/api/v1/products/", {
        params: { page, limit },
      });
      return data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 10 * 60 * 1000,    // 10 minutes (formerly cacheTime)
  });
};
```

#### Feature-Specific Zustand Store (UI State)
```typescript
// src/features/inventory/stores/useInventoryFilter.ts
import { create } from "zustand";

interface InventoryFilter {
  sortBy: "name" | "price" | "stock";
  searchTerm: string;
  setSortBy: (field: "name" | "price" | "stock") => void;
  setSearchTerm: (term: string) => void;
}

export const useInventoryFilter = create<InventoryFilter>((set) => ({
  sortBy: "name",
  searchTerm: "",
  setSortBy: (field) => set({ sortBy: field }),
  setSearchTerm: (term) => set({ searchTerm: term }),
}));
```

### 2. API Integration Pattern

#### Configured Axios Instance
```typescript
// src/api/axios.ts
import axios from "axios";
import { useAuthStore } from "@/store/useAuthStore";
import { useTenantStore } from "@/store/useTenantStore";

export const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  timeout: 10000,
});

// Request interceptor: Add auth + tenant headers
apiClient.interceptors.request.use((config) => {
  const { token } = useAuthStore.getState();
  const { tenantId } = useTenantStore.getState();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if (tenantId) {
    config.headers["X-Tenant-ID"] = tenantId;
  }

  return config;
});

// Response interceptor: Handle 401, toast errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout();
      // Redirect to login
      window.location.href = "/en/auth/login";
    }
    
    // Toast notification for errors
    const message = error.response?.data?.detail || "An error occurred";
    // Trigger toast (assumes toast context/hook exists)
    console.error(message);
    
    return Promise.reject(error);
  }
);
```

#### Custom Query Hooks
```typescript
// src/features/inventory/api/useCreateProduct.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/axios";

export const useCreateProduct = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateProductPayload) => {
      const { data: response } = await apiClient.post(
        "/api/v1/products/",
        data
      );
      return response;
    },
    onSuccess: () => {
      // Invalidate products list to refetch
      queryClient.invalidateQueries({ queryKey: ["products"] });
    },
    onError: (error) => {
      console.error("Failed to create product:", error);
    },
  });
};

// Usage in component:
const { mutate, isPending } = useCreateProduct();
const handleSubmit = (data) => {
  mutate(data, {
    onSuccess: () => {
      // Close form, show success toast
    },
  });
};
```

### 3. Form Handling Pattern

#### Validation Schema
```typescript
// src/features/inventory/validations/productSchema.ts
import { z } from "zod";

export const productSchema = z.object({
  sku: z.string().min(1, "SKU is required"),
  name: z.string().min(2, "Name must be at least 2 characters"),
  price: z.coerce.number().min(0, "Price must be positive"),
  stock: z.coerce.number().int().min(0, "Stock must be non-negative"),
  description: z.string().optional(),
});

export type CreateProductPayload = z.infer<typeof productSchema>;
```

#### Form Component
```typescript
// src/features/inventory/components/ProductForm.tsx
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { productSchema } from "../validations/productSchema";
import { useCreateProduct } from "../api/useCreateProduct";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function ProductForm() {
  const { mutate, isPending } = useCreateProduct();
  const form = useForm({
    resolver: zodResolver(productSchema),
    defaultValues: { sku: "", name: "", price: 0, stock: 0 },
  });

  const onSubmit = form.handleSubmit((data) => {
    mutate(data);
  });

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div>
        <label htmlFor="sku">SKU</label>
        <Input
          id="sku"
          {...form.register("sku")}
          aria-invalid={!!form.formState.errors.sku}
        />
        {form.formState.errors.sku && (
          <p className="text-red-500">{form.formState.errors.sku.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="name">Product Name</label>
        <Input id="name" {...form.register("name")} />
        {form.formState.errors.name && (
          <p className="text-red-500">{form.formState.errors.name.message}</p>
        )}
      </div>

      <Button type="submit" disabled={isPending}>
        {isPending ? "Creating..." : "Create Product"}
      </Button>
    </form>
  );
}
```

### 4. Page Structure (Protected Routes)

```typescript
// src/app/[locale]/dashboard/inventory/page.tsx
"use client"; // Client component for hooks

import { useProducts } from "@/features/inventory/api/useProducts";
import { ProductsList } from "@/features/inventory/components/ProductsList";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { useTranslations } from "next-intl";

export default function InventoryPage() {
  const t = useTranslations("inventory");
  const { data, isLoading, error } = useProducts();

  if (isLoading) return <div>{t("loading")}</div>;
  if (error) return <div>{t("error")}</div>;

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold">{t("title")}</h1>
        <Link href="/dashboard/inventory/create">
          <Button>{t("create_product")}</Button>
        </Link>
      </div>

      <ProductsList products={data.results} />
    </div>
  );
}
```

### 5. Internationalization (i18n)

#### Message File Structure
```json
// messages/en.json
{
  "common": {
    "loading": "Loading...",
    "error": "An error occurred",
    "save": "Save",
    "cancel": "Cancel",
    "delete": "Delete"
  },
  "inventory": {
    "title": "Products",
    "loading": "Loading products...",
    "error": "Failed to load products",
    "create_product": "Create Product",
    "sku": "SKU",
    "name": "Product Name",
    "price": "Price"
  },
  "sales": {
    "title": "Orders",
    "create_order": "New Order"
  }
}
```

#### Usage in Components
```typescript
import { useTranslations } from "next-intl";

export function ProductsList() {
  const t = useTranslations("inventory");
  
  return (
    <div>
      <h2>{t("title")}</h2>
      <p>{t("loading")}</p>
    </div>
  );
}
```

### 6. Layout System

#### Root Layout (Auth Check + Providers)
```typescript
// src/app/[locale]/layout.tsx
import { notFound } from "next/navigation";
import { getRequestConfig } from "next-intl/server";
import { QueryProvider } from "@/providers/QueryProvider";

const locales = ["en", "fr", "sw"];

export default async function RootLayout({
  children,
  params: { locale },
}: {
  children: React.ReactNode;
  params: { locale: string };
}) {
  if (!locales.includes(locale)) {
    notFound();
  }

  return (
    <html lang={locale}>
      <body>
        <QueryProvider>
          {children}
        </QueryProvider>
      </body>
    </html>
  );
}
```

#### Protected Dashboard Layout
```typescript
// src/app/[locale]/dashboard/layout.tsx
"use client";

import { useAuthStore } from "@/store/useAuthStore";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Sidebar } from "@/components/common/Sidebar";
import { Header } from "@/components/common/Header";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { token } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    if (!token) {
      router.push("/en/auth/login");
    }
  }, [token, router]);

  if (!token) {
    return null;
  }

  return (
    <div className="flex h-screen">
      <Sidebar />
      <main className="flex-1 flex flex-col">
        <Header />
        <div className="flex-1 overflow-auto p-6">
          {children}
        </div>
      </main>
    </div>
  );
}
```

---

## 🔐 Authentication Flow

### 1. Login Page
```typescript
// src/app/[locale]/auth/login/page.tsx
"use client";

import { useRouter } from "next/navigation";
import { useAuthStore } from "@/store/useAuthStore";
import { apiClient } from "@/api/axios";
import { LoginForm } from "@/features/auth/components/LoginForm";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuthStore();

  const handleLogin = async (credentials: { email: string; password: string }) => {
    try {
      const { data } = await apiClient.post("/api/v1/auth/login/", credentials);
      login(data.access, data.user);
      router.push("/en/dashboard");
    } catch (error) {
      console.error("Login failed:", error);
    }
  };

  return <LoginForm onSubmit={handleLogin} />;
}
```

### 2. Token Refresh
```typescript
// src/features/auth/utils/token.ts
import { apiClient } from "@/api/axios";
import { useAuthStore } from "@/store/useAuthStore";

export async function refreshToken(refreshToken: string) {
  try {
    const { data } = await apiClient.post("/api/v1/auth/refresh/", {
      refresh: refreshToken,
    });
    const { login } = useAuthStore.getState();
    login(data.access, data.user);
    return data.access;
  } catch (error) {
    console.error("Token refresh failed:", error);
    useAuthStore.getState().logout();
    throw error;
  }
}
```

### 3. Logout
```typescript
// Usage anywhere
import { useAuthStore } from "@/store/useAuthStore";

const { logout } = useAuthStore();

const handleLogout = () => {
  logout();
  // Axios interceptor will redirect to login on next 401
};
```

---

## 🎨 Component Library (shadcn/ui)

All UI components come from shadcn/ui, customized with Tailwind. Common components:

### Button
```typescript
import { Button } from "@/components/ui/button";

<Button variant="primary">Click me</Button>
<Button variant="secondary" disabled>Disabled</Button>
<Button variant="destructive">Delete</Button>
```

### Card
```typescript
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

<Card>
  <CardHeader>
    <CardTitle>Product Stats</CardTitle>
  </CardHeader>
  <CardContent>
    {/* Content */}
  </CardContent>
</Card>
```

### Dialog (Modal)
```typescript
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";

<Dialog open={isOpen} onOpenChange={setIsOpen}>
  <DialogContent>
    <DialogHeader>
      <DialogTitle>Confirm Delete</DialogTitle>
    </DialogHeader>
    {/* Content */}
  </DialogContent>
</Dialog>
```

### Form (React Hook Form Integration)
```typescript
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form";

<Form {...form}>
  <FormField
    control={form.control}
    name="email"
    render={({ field }) => (
      <FormItem>
        <FormLabel>Email</FormLabel>
        <FormControl>
          <Input placeholder="user@example.com" {...field} />
        </FormControl>
        <FormMessage />
      </FormItem>
    )}
  />
</Form>
```

### Data Table
Custom component for displaying lists with sorting, filtering, pagination:
```typescript
import { DataTable } from "@/components/common/DataTable";

const columns = [
  {
    accessorKey: "name",
    header: "Name",
  },
  {
    accessorKey: "price",
    header: "Price",
    cell: ({ row }) => `$${row.original.price}`,
  },
];

<DataTable data={products} columns={columns} />
```

---

## 📊 Data Table Patterns

### Basic Implementation
```typescript
// src/features/inventory/components/ProductsList.tsx
import { DataTable } from "@/components/common/DataTable";
import { ColumnDef } from "@tanstack/react-table";
import { Product } from "@/features/inventory/types/product";

const columns: ColumnDef<Product>[] = [
  {
    accessorKey: "sku",
    header: "SKU",
  },
  {
    accessorKey: "name",
    header: "Product Name",
  },
  {
    accessorKey: "price",
    header: "Price",
    cell: ({ row }) => `$${row.original.price.toFixed(2)}`,
  },
  {
    accessorKey: "stock",
    header: "Stock",
  },
  {
    id: "actions",
    cell: ({ row }) => (
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="ghost" size="sm">Actions</Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          <DropdownMenuItem onClick={() => openEditForm(row.original)}>
            Edit
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => deleteProduct(row.original.id)}>
            Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    ),
  },
];

export function ProductsList({ products }: { products: Product[] }) {
  return <DataTable columns={columns} data={products} />;
}
```

---

## 🚀 Development Workflow

### Setup
```bash
# Install dependencies
npm install

# Set up environment variables
cp .env.example .env.local
# Edit .env.local with your backend URL

# Start development server
npm run dev
# http://localhost:3000
```

### Common Tasks
```bash
# Run linting
npm run lint

# Format code
npm run format

# Build for production
npm run build

# Run locally (production build)
npm run start

# Docker (local dev)
docker-compose -f docker-compose.local.yml up
```

### Using `just` Commands
```bash
just dev           # Start dev server
just lint          # Run linting
just build         # Build for production
just docker-up     # Docker Compose up
just docker-down   # Docker Compose down
```

---

## 🏃 Performance Best Practices

### 1. Code Splitting
- Use dynamic imports for heavy features:
  ```typescript
  const ReportsModule = dynamic(() => import("@/features/reports"), {
    loading: () => <LoadingSpinner />,
  });
  ```

### 2. Image Optimization
- Always use Next.js `Image` component:
  ```typescript
  import Image from "next/image";
  <Image src="/logo.png" alt="Logo" width={100} height={100} />
  ```

### 3. Query Optimization
- Set appropriate `staleTime` and `gcTime`:
  ```typescript
  useQuery({
    queryKey: ["products"],
    queryFn: fetchProducts,
    staleTime: 5 * 60 * 1000,  // 5 min
    gcTime: 10 * 60 * 1000,    // 10 min
  });
  ```

### 4. Memoization
- Use `useMemo` for expensive computations:
  ```typescript
  const filteredProducts = useMemo(
    () => products.filter((p) => p.name.includes(searchTerm)),
    [products, searchTerm]
  );
  ```

### 5. Debouncing
- Debounce search inputs:
  ```typescript
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 300);
  
  useEffect(() => {
    // Fetch with debouncedSearch
  }, [debouncedSearch]);
  ```

---

## ✅ Component Development Checklist

Before submitting a component:

- [ ] **TypeScript**: No `any` types, properly typed props
- [ ] **Accessibility**: ARIA labels, semantic HTML, keyboard navigation
- [ ] **Responsive**: Mobile, tablet, desktop layouts work
- [ ] **Error Handling**: Handles loading, error, empty states
- [ ] **i18n**: All text strings use `t()` from `next-intl`
- [ ] **Tests**: Unit tests for complex logic
- [ ] **Performance**: Memoized where appropriate, no unnecessary re-renders
- [ ] **Styling**: Uses Tailwind utilities, consistent with design system
- [ ] **Documentation**: JSDoc comments for public APIs
- [ ] **No Console Warnings**: Clean console output

---

## 🐛 Debugging & Troubleshooting

### Issue: Token not being sent in requests
**Check**: 
- Verify `useAuthStore` has token: `console.log(useAuthStore.getState())`
- Check Axios interceptor is running
- Verify Bearer token format in Network tab

### Issue: Component not re-rendering after mutation
**Fix**: Invalidate related queries:
```typescript
const queryClient = useQueryClient();
queryClient.invalidateQueries({ queryKey: ["products"] });
```

### Issue: i18n key missing
**Fix**: Add key to `messages/en.json`, `messages/fr.json`, `messages/sw.json`

### Issue: Form validation not working
**Check**: 
- Zod schema matches field names
- `zodResolver` is passed to `useForm`
- Field names in `register()` match schema

### Issue: Page not loading after login
**Check**:
- Token is stored in `useAuthStore`
- Redirect is happening correctly
- Protected layout is checking auth

---

## 📁 Adding a New Feature

### Step 1: Create Feature Directory
```bash
mkdir -p src/features/new-feature/{api,components,stores,types,validations}
```

### Step 2: Define Types
```typescript
// src/features/new-feature/types/index.ts
export interface Item {
  id: string;
  name: string;
  created_at: string;
}
```

### Step 3: Create API Hooks
```typescript
// src/features/new-feature/api/useItems.ts
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/axios";

export const useItems = () => {
  return useQuery({
    queryKey: ["items"],
    queryFn: () => apiClient.get("/api/v1/items/"),
  });
};
```

### Step 4: Create Components
```typescript
// src/features/new-feature/components/ItemsList.tsx
import { useItems } from "../api/useItems";

export function ItemsList() {
  const { data, isLoading } = useItems();
  
  if (isLoading) return <div>Loading...</div>;
  
  return (
    <ul>
      {data?.map((item) => <li key={item.id}>{item.name}</li>)}
    </ul>
  );
}
```

### Step 5: Create Page
```typescript
// src/app/[locale]/dashboard/new-feature/page.tsx
"use client";

import { ItemsList } from "@/features/new-feature/components/ItemsList";

export default function NewFeaturePage() {
  return (
    <div>
      <h1>New Feature</h1>
      <ItemsList />
    </div>
  );
}
```

### Step 6: Add Navigation
Update `Sidebar.tsx` to include link to new feature

---

## 🎯 Routing & Navigation

### Locale-Aware Routing
```typescript
// Using next/link with locale
import Link from "next/link";

<Link href="/en/dashboard/products">Products</Link>
<Link href="/fr/dashboard/products">Produits</Link>

// Using useRouter
import { useRouter } from "next/navigation";

const router = useRouter();
router.push("/en/dashboard/products");
```

### Breadcrumb Navigation
```typescript
// src/components/common/Breadcrumb.tsx
import { usePathname } from "next/navigation";

export function Breadcrumb() {
  const pathname = usePathname();
  // Parse pathname and render breadcrumbs
}
```

---

## 📈 Monitoring & Analytics

### Error Tracking
Consider integration with Sentry for production:
```typescript
import * as Sentry from "@sentry/nextjs";

export function captureException(error: Error) {
  Sentry.captureException(error);
}
```

### Performance Metrics
Use Web Vitals:
```typescript
import { reportWebVitals } from "next/web-vitals";

reportWebVitals((metric) => {
  console.log(metric);
  // Send to analytics
});
```

---

## 🔄 Git Workflow

### Conventional Commits
```
feat(inventory): add bulk product import
fix(sales): correct tax calculation
refactor(auth): simplify token refresh logic
docs: update README
```

### Branch Naming
```
feature/inventory-bulk-import
fix/sales-tax-bug
refactor/auth-service
```

### PR Checklist
- [ ] Conventional commit message
- [ ] Code passes linting (`npm run lint`)
- [ ] TypeScript passes (`npm run build`)
- [ ] Component has accessibility attributes
- [ ] i18n keys added to all message files
- [ ] Tests written (if applicable)
- [ ] No console warnings/errors
- [ ] Responsive design verified

---

## 🧪 Testing Strategy

### Unit Tests (Hooks, Utils)
```typescript
// src/features/inventory/__tests__/useInventoryFilter.test.ts
import { renderHook, act } from "@testing-library/react";
import { useInventoryFilter } from "../stores/useInventoryFilter";

describe("useInventoryFilter", () => {
  it("should update search term", () => {
    const { result } = renderHook(() => useInventoryFilter());
    
    act(() => {
      result.current.setSearchTerm("test");
    });
    
    expect(result.current.searchTerm).toBe("test");
  });
});
```

### Component Tests
```typescript
// src/features/inventory/__tests__/ProductForm.test.tsx
import { render, screen } from "@testing-library/react";
import { ProductForm } from "../components/ProductForm";

describe("ProductForm", () => {
  it("renders form fields", () => {
    render(<ProductForm />);
    
    expect(screen.getByLabelText("SKU")).toBeInTheDocument();
    expect(screen.getByLabelText("Product Name")).toBeInTheDocument();
  });
});
```

---

## 📚 Environment Variables

### `.env.local`
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=Biashara One Admin
NEXT_PUBLIC_DEFAULT_LOCALE=en
```

### Runtime vs Build-Time
- **`NEXT_PUBLIC_*`**: Exposed to browser (build-time)
- **Other variables**: Server-only (runtime)

---

## 🏁 Project Initialization Checklist

- [ ] Next.js 15 project created
- [ ] TypeScript strict mode enabled
- [ ] Tailwind CSS configured
- [ ] shadcn/ui initialized
- [ ] ESLint configured
- [ ] i18n (next-intl) set up
- [ ] Zustand stores created (auth, tenant)
- [ ] Axios configured with interceptors
- [ ] TanStack Query provider set up
- [ ] Login page implemented
- [ ] Protected dashboard layout created
- [ ] Sidebar navigation component built
- [ ] First feature module scaffolded (inventory or sales)
- [ ] Docker Compose local setup
- [ ] GitHub Actions CI/CD workflow
- [ ] README with setup instructions

---

## 📖 Quick Reference

### Add shadcn Component
```bash
npx shadcn-ui@latest add button
```

### Run Dev Server
```bash
npm run dev
```

### Build & Test
```bash
npm run build && npm run lint
```

### Docker Setup
```bash
docker-compose -f docker-compose.local.yml up
```

### Format Code
```bash
npm run format
```

---

## 🔗 Links & Resources

- **Next.js Docs**: https://nextjs.org/docs
- **shadcn/ui Docs**: https://ui.shadcn.com/
- **Tailwind CSS**: https://tailwindcss.com/docs
- **React Hook Form**: https://react-hook-form.com/
- **Zod**: https://zod.dev/
- **TanStack Query**: https://tanstack.com/query/latest
- **Zustand**: https://github.com/pmndrs/zustand
- **next-intl**: https://next-intl-docs.vercel.app/

---

**Last Updated**: April 18, 2026  
**Maintainers**: Biashara Frontend Team  
**Status**: Production Ready