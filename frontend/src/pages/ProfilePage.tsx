import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { getApiErrorMessage } from "@/api/client";
import { usersApi } from "@/api/users";
import { Button } from "@/components/ui/Button";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";

const profileSchema = z.object({ full_name: z.string().min(1, "Full name is required").max(255) });
type ProfileFormValues = z.infer<typeof profileSchema>;

export default function ProfilePage() {
  const { user, refreshCurrentUser } = useAuth();
  const { showToast } = useToast();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: { full_name: user?.full_name ?? "" },
  });

  const mutation = useMutation({
    mutationFn: (values: ProfileFormValues) => usersApi.updateProfile(values.full_name),
    onSuccess: async () => {
      showToast("Profile updated.");
      await refreshCurrentUser();
    },
    onError: (error) => showToast(getApiErrorMessage(error), "error"),
  });

  if (!user) return null;

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-[0.3em] text-seal-600">Personal Record</p>
        <h1 className="mt-1 font-display text-3xl font-semibold text-ink-900">Profile</h1>
      </div>
      <Card>
        <CardHeader>
          <h2 className="font-display font-semibold text-ink-900">Account Details</h2>
        </CardHeader>
        <CardBody>
          <form noValidate onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <Input label="Email" value={user.email} disabled />
            <Input label="Role" value={user.role} disabled />
            <Input label="Full name" error={errors.full_name?.message} {...register("full_name")} />
            <div className="flex justify-end">
              <Button type="submit" isLoading={isSubmitting || mutation.isPending}>
                Save Changes
              </Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
