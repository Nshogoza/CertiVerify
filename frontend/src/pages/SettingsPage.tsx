import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";

import { getApiErrorMessage } from "@/api/client";
import { usersApi } from "@/api/users";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useToast } from "@/context/ToastContext";
import { changePasswordSchema, type ChangePasswordFormValues } from "@/schemas/auth";

export default function SettingsPage() {
  const { showToast } = useToast();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormValues>({ resolver: zodResolver(changePasswordSchema) });

  const mutation = useMutation({
    mutationFn: (values: ChangePasswordFormValues) => usersApi.changePassword(values.current_password, values.new_password),
    onSuccess: () => {
      showToast("Password changed. Please log in again on other devices.");
      reset();
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Preferences</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Settings</h1>
      </div>
      <Card>
        <CardHeader>
          <h2 className="font-display font-semibold text-ink-900">Change Password</h2>
        </CardHeader>
        <CardBody>
          <form noValidate onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <Input
              label="Current password"
              type="password"
              error={errors.current_password?.message}
              {...register("current_password")}
            />
            <Input
              label="New password"
              type="password"
              error={errors.new_password?.message}
              {...register("new_password")}
            />
            <Input
              label="Confirm new password"
              type="password"
              error={errors.confirm_password?.message}
              {...register("confirm_password")}
            />
            <div className="flex justify-end">
              <Button type="submit" isLoading={isSubmitting || mutation.isPending}>
                Update Password
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
