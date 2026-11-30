import type { ReactElement } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./lib/auth";
import { Loading } from "./components/ui";
import Login, { HOME } from "./pages/Login";
import Prices from "./pages/Prices";
import MemberHome from "./pages/member/Home";
import MemberNew from "./pages/member/New";
import MemberRequestDetail from "./pages/member/RequestDetail";
import DriverRoute from "./pages/driver/RoutePage";
import DriverStop from "./pages/driver/StopPage";
import DriverNav from "./pages/driver/NavPage";
import DriverDeliver from "./pages/driver/DeliverPage";
import DriverDropoff from "./pages/driver/DropoffPage";
import DriverNavDrop from "./pages/driver/NavDropPage";
import PartnerHome from "./pages/partner/Home";
import AdminOverview from "./pages/admin/Overview";
import AdminDispatch from "./pages/admin/Dispatch";
import AdminLog from "./pages/admin/Log";
import AdminPartners from "./pages/admin/Partners";
import AdminSettings from "./pages/admin/Settings";
import AdminTraining from "./pages/admin/Training";
import AdminDemo from "./pages/admin/Demo";
import AdminImpact from "./pages/admin/Impact";

function Guard({ children }: { children: ReactElement }) {
  const { user, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!user) return <Navigate to="/login" replace />;
  return children;
}
function Index() {
  const { user, ready } = useAuth();
  if (!ready) return <Loading />;
  return <Navigate to={user ? HOME[user.role] : "/login"} replace />;
}
const G = (el: ReactElement) => <Guard>{el}</Guard>;

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Index />} />
          <Route path="/login" element={<Login />} />
          <Route path="/member" element={G(<MemberHome />)} />
          <Route path="/member/new" element={G(<MemberNew />)} />
          <Route path="/member/requests/:id" element={G(<MemberRequestDetail />)} />
          <Route path="/driver" element={G(<DriverRoute />)} />
          <Route path="/driver/stop/:id" element={G(<DriverStop />)} />
          <Route path="/driver/nav/:id" element={G(<DriverNav />)} />
          <Route path="/driver/deliver" element={G(<DriverDeliver />)} />
          <Route path="/driver/drop/:id" element={G(<DriverDropoff />)} />
          <Route path="/driver/nav-drop/:id" element={G(<DriverNavDrop />)} />
          <Route path="/partner" element={G(<PartnerHome />)} />
          <Route path="/admin" element={G(<AdminOverview />)} />
          <Route path="/admin/dispatch" element={G(<AdminDispatch />)} />
          <Route path="/admin/log" element={G(<AdminLog />)} />
          <Route path="/admin/partners" element={G(<AdminPartners />)} />
          <Route path="/admin/settings" element={G(<AdminSettings />)} />
          <Route path="/admin/training" element={G(<AdminTraining />)} />
          <Route path="/admin/demo" element={G(<AdminDemo />)} />
          <Route path="/admin/impact" element={G(<AdminImpact />)} />
          <Route path="/prices" element={G(<Prices />)} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
