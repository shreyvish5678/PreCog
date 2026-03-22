import { BrowserRouter, Route, Routes } from "react-router-dom";
import IndexPage from "@/pages/Index";
import DemoPage from "@/pages/Demo";
import NotFoundPage from "@/pages/NotFound";

const App = () => (
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<IndexPage />} />
      <Route path="/demo" element={<DemoPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  </BrowserRouter>
);

export default App;
