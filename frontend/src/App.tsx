import { BrowserRouter, Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import ResumeJobs from "./pages/ResumeJobs";
import WorkdayApply from "./pages/WorkdayApply";
import Tracker from "./pages/Tracker";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<ResumeJobs />} />
          <Route path="workday" element={<WorkdayApply />} />
          <Route path="tracker" element={<Tracker />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
