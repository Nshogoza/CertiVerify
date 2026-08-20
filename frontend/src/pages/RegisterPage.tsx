import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";

import { getApiErrorMessage } from "@/api/client";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/context/AuthContext";
import { registerSchema, type RegisterFormValues } from "@/schemas/auth";

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [succeeded, setSucceeded] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({ resolver: zodResolver(registerSchema) });

  async function onSubmit(values: RegisterFormValues) {
    setServerError(null);
    try {
      await registerUser(values.email, values.password, values.full_name);
      setSucceeded(true);
      setTimeout(() => navigate("/login"), 2000);
    } catch (error) {
      setServerError(getApiErrorMessage(error));
    }
  }

  return (
    <AuthLayout title="Create your account" subtitle="For recipients viewing and downloading their own certificates.">
      {succeeded ? (
        <p className="text-sm text-forest-500">
          Account created. Check your email to verify your address — redirecting you to log in…
        </p>
      ) : (
        <form noValidate onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <Input label="Full name" error={errors.full_name?.message} {...register("full_name")} />
          <Input label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register("email")} />
          <Input
            label="Password"
            type="password"
            autoComplete="new-password"
            hint="At least 8 characters."
            error={errors.password?.message}
            {...register("password")}
          />

          {serverError && <p className="text-sm text-seal-600">{serverError}</p>}

          <Button type="submit" className="w-full" isLoading={isSubmitting}>
            Sign up
          </Button>
        </form>
      )}

      <p className="mt-5 text-center text-xs font-semibold uppercase tracking-wide text-ink-500">
        Already have an account?{" "}
        <Link to="/login" className="hover:text-seal-600">
          Log in
        </Link>
      </p>
    </AuthLayout>
  );
}
