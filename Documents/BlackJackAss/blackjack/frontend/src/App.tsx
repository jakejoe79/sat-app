import { QueryClientProvider } from "react-query";
import { queryClient } from "./api/queryClient";
import { DashboardPage } from "./pages/DashboardPage";

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-zinc-950 text-zinc-100">
        <header className="border-b border-zinc-800 bg-zinc-900/50 backdrop-blur-sm">
          <div className="container mx-auto px-4 py-4">
            <h1 className="text-2xl font-bold text-green-500">BlackJack</h1>
          </div>
        </header>
        <main className="container mx-auto px-4 py-8">
          <DashboardPage />
        </main>
      </div>
    </QueryClientProvider>
  );
}

export default App;
