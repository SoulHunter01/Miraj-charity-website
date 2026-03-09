import { useState } from "react";
import { apiJson } from "../services/apiAuth";
import Button from "../components/common/Button";
import { Mail } from "lucide-react"; // Icon for OTP input

import Navbar from "../components/common/Navbar";
import Footer from "../components/common/Footer";
import Toast from "../components/common/Toast";

export default function VerifyEmail() {
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [error, setError] = useState("");
  
  const verify = async () => {
    try {
      await apiJson("/api/auth/verify-email/", {
        method: "POST",
        auth: false,
        body: { email, otp },
      });
      window.location.href = "/login"; // Redirect to login after successful verification
    } catch (e) {
      setError(e.message || "Invalid OTP");
    }
  };

  const resend = async () => {
    try {
      await apiJson("/api/auth/resend-email-otp/", {
        method: "POST",
        auth: false,
        body: { email },
      });
    } catch (e) {
      setError(e.message || "Could not resend OTP");
    }
  };

  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      <Toast message={error} onClose={() => setError("")} />

      <main className="bg-emerald-50/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="max-w-2xl mx-auto text-center">
            <h1 className="text-4xl font-bold text-emerald-800 mb-4">Verify Your Email</h1>

            <div className="flex justify-center gap-3 mb-10">
              <span className="h-1.5 w-12 rounded-full bg-emerald-500" />
              <span className="h-1.5 w-16 rounded-full bg-sky-400/70" />
              <span className="h-1.5 w-16 rounded-full bg-sky-400/70" />
            </div>

            <form onSubmit={(e) => { e.preventDefault(); verify(); }} className="space-y-4 max-w-lg mx-auto">
              <div className="relative mb-3">
                <input
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="Email you signed up with"
                  type="email"
                  className="w-full h-12 px-4 rounded-full border border-emerald-200 bg-white
                             focus:outline-none focus:ring-2 focus:ring-emerald-200"
                />
              </div>

              <div className="relative">
                <Mail className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-emerald-700" />
                <input
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  placeholder="Enter OTP"
                  className="w-full h-12 pl-12 pr-4 rounded-full border border-emerald-200 bg-white
                             focus:outline-none focus:ring-2 focus:ring-emerald-200"
                />
              </div>

              <div className="pt-6 flex flex-col items-center gap-3">
                <Button
                  type="submit"
                  variant="secondary"
                  size="md"
                  className="rounded-full px-10 border-emerald-300 text-emerald-800 hover:bg-emerald-50"
                >
                  Verify
                </Button>

                <button
                  type="button"
                  className="text-sm text-emerald-700 hover:underline"
                  onClick={resend}
                >
                  Resend OTP
                </button>
              </div>
            </form>

            <div className="mt-8 text-sm text-gray-600">
              Already verified?{" "}
              <button
                className="text-emerald-700 font-semibold hover:underline"
                onClick={() => window.location.href = "/login"}
              >
                Go to Login
              </button>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
