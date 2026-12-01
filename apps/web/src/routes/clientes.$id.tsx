import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import {
  createCommitment,
  getCustomer,
  updateCommitmentStatus,
  updateCustomer,
} from "../api/generated/sdk.gen";
import {
  Card,
  ErrorNote,
  Nav,
  PageHeader,
  Spinner,
  StatusBadge,
  formatDateTime,
} from "../components/ui";

const waLink = (phone: string) => {
  const digits = phone.replace(/\D/g, "");
  const withCountry =
    digits.length >= 10 && digits.length <= 11 && !digits.startsWith("55")
      ? `55${digits}`
      : digits;
  return `https://wa.me/${withCountry}`;
};

const CustomerPage = () => {
  const { id } = Route.useParams();
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ name: "", business_name: "", notes: "" });
  const [commitmentForm, setCommitmentForm] = useState({
    description: "",
    promised_at: "",
  });

  const customer = useQuery({
    queryKey: ["customer", id],
    queryFn: () => getCustomer({ path: { customer_id: id } }).then((r) => r.data!),
  });

  useEffect(() => {
    if (customer.data) {
      setForm({
        name: customer.data.name ?? "",
        business_name: customer.data.business_name ?? "",
        notes: customer.data.notes ?? "",
      });
    }
  }, [customer.data]);

  const save = useMutation({
    mutationFn: () =>
      updateCustomer({
        path: { customer_id: id },
        body: {
          name: form.name || null,
          business_name: form.business_name || null,
          notes: form.notes,
        },
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["customer", id] });
      void queryClient.invalidateQueries({ queryKey: ["customers"] });
    },
  });

  const createCommitmentMutation = useMutation({
    mutationFn: () =>
      createCommitment({
        body: {
          customer_id: id,
          description: commitmentForm.description,
          promised_at: new Date(commitmentForm.promised_at).toISOString(),
        },
      }),
    onSuccess: () => {
      setCommitmentForm({ description: "", promised_at: "" });
      void queryClient.invalidateQueries({ queryKey: ["customer", id] });
      void queryClient.invalidateQueries({ queryKey: ["commitments"] });
      void queryClient.invalidateQueries({ queryKey: ["summary"] });
    },
  });

  const setCommitmentStatus = useMutation({
    mutationFn: ({ commitmentId, status }: { commitmentId: string; status: string }) =>
      updateCommitmentStatus({ path: { commitment_id: commitmentId }, body: { status } }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["customer", id] });
      void queryClient.invalidateQueries({ queryKey: ["commitments"] });
    },
  });

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-4xl px-6 py-8">
        {customer.isLoading ? (
          <Spinner />
        ) : customer.isError ? (
          <ErrorNote error={customer.error} />
        ) : customer.data ? (
          <>
            <p className="mb-2 text-sm">
              <Link to="/" className="text-slate-500 hover:text-slate-800 hover:underline">
                ← Clientes
              </Link>
            </p>
            <PageHeader
              title={customer.data.name ?? customer.data.phone}
              subtitle={[
                customer.data.business_name,
                customer.data.phone,
                `origem: ${customer.data.source}`,
              ]
                .filter(Boolean)
                .join(" · ")}
              action={
                customer.data.phone ? (
                  <a
                    href={waLink(customer.data.phone)}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-lg border border-emerald-300 px-3 py-1.5 text-sm font-medium text-emerald-700 hover:bg-emerald-50"
                  >
                    WhatsApp
                  </a>
                ) : undefined
              }
            />

            <Card className="mb-6">
              <form
                className="grid gap-4 sm:grid-cols-2"
                onSubmit={(event) => {
                  event.preventDefault();
                  save.mutate();
                }}
              >
                <label className="flex flex-col gap-1 text-sm">
                  <span className="text-slate-600">Nome</span>
                  <input
                    value={form.name}
                    onChange={(event) => setForm({ ...form, name: event.target.value })}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                  />
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  <span className="text-slate-600">Nome do negócio</span>
                  <input
                    value={form.business_name}
                    onChange={(event) => setForm({ ...form, business_name: event.target.value })}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                  />
                </label>
                <label className="flex flex-col gap-1 text-sm sm:col-span-2">
                  <span className="text-slate-600">Anotações</span>
                  <textarea
                    value={form.notes}
                    onChange={(event) => setForm({ ...form, notes: event.target.value })}
                    rows={3}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                  />
                </label>
                <div className="flex items-center gap-3 sm:col-span-2">
                  <button
                    type="submit"
                    disabled={save.isPending}
                    className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
                  >
                    {save.isPending ? "Salvando…" : "Salvar"}
                  </button>
                  {save.isSuccess && !save.isPending ? (
                    <span className="text-sm text-emerald-600">Salvo.</span>
                  ) : null}
                  {save.isError ? <ErrorNote error={save.error} /> : null}
                </div>
              </form>
            </Card>

            <Card className="mb-6">
              <h2 className="mb-4 text-lg font-semibold text-slate-900">Compromissos</h2>
              <form
                className="mb-4 grid gap-3 sm:grid-cols-[1fr_auto_auto]"
                onSubmit={(event) => {
                  event.preventDefault();
                  createCommitmentMutation.mutate();
                }}
              >
                <input
                  required
                  value={commitmentForm.description}
                  onChange={(event) =>
                    setCommitmentForm({ ...commitmentForm, description: event.target.value })
                  }
                  placeholder="O que o cliente prometeu?"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                />
                <input
                  required
                  type="datetime-local"
                  value={commitmentForm.promised_at}
                  onChange={(event) =>
                    setCommitmentForm({ ...commitmentForm, promised_at: event.target.value })
                  }
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={
                    createCommitmentMutation.isPending ||
                    !commitmentForm.description ||
                    !commitmentForm.promised_at
                  }
                  className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
                >
                  {createCommitmentMutation.isPending ? "Adicionando…" : "Adicionar"}
                </button>
                {createCommitmentMutation.isError ? (
                  <div className="sm:col-span-3">
                    <ErrorNote error={createCommitmentMutation.error} />
                  </div>
                ) : null}
              </form>
              {customer.data.commitments.length === 0 ? (
                <p className="text-sm text-slate-500">
                  Nenhum compromisso registrado. Quando o cliente promete algo na conversa, o
                  agente anota aqui.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {customer.data.commitments.map((commitment) => (
                    <li key={commitment.id} className="flex flex-wrap items-center gap-3 py-3">
                      <div className="min-w-0 flex-1">
                        <p className="text-sm text-slate-900">{commitment.description}</p>
                        <p className="text-xs text-slate-500">
                          {formatDateTime(commitment.promised_at)} ·{" "}
                          {commitment.reminded_at
                            ? `lembrete enviado ${formatDateTime(commitment.reminded_at)}`
                            : "lembrete agendado"}
                        </p>
                      </div>
                      <StatusBadge status={commitment.status} />
                      {commitment.status === "pending" ? (
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() =>
                              setCommitmentStatus.mutate({
                                commitmentId: commitment.id,
                                status: "done",
                              })
                            }
                            className="rounded-lg border border-emerald-300 px-3 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-50"
                          >
                            Concluir
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              setCommitmentStatus.mutate({
                                commitmentId: commitment.id,
                                status: "cancelled",
                              })
                            }
                            className="rounded-lg border border-slate-300 px-3 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
                          >
                            Cancelar
                          </button>
                        </div>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card>
              <h2 className="mb-4 text-lg font-semibold text-slate-900">Conversa</h2>
              {customer.data.interactions.length === 0 ? (
                <p className="text-sm text-slate-500">Nenhuma mensagem registrada.</p>
              ) : (
                <ul className="flex flex-col gap-2">
                  {customer.data.interactions.map((interaction) => (
                    <li
                      key={interaction.id}
                      className={`max-w-[80%] rounded-xl px-4 py-2 text-sm ${
                        interaction.direction === "in"
                          ? "bg-slate-100 text-slate-900"
                          : "self-end bg-slate-900 text-white"
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{interaction.text}</p>
                      <p
                        className={`mt-1 text-[10px] ${
                          interaction.direction === "in" ? "text-slate-500" : "text-slate-300"
                        }`}
                      >
                        {formatDateTime(interaction.occurred_at)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </>
        ) : null}
      </main>
    </>
  );
};

export const Route = createFileRoute("/clientes/$id")({
  component: CustomerPage,
});
