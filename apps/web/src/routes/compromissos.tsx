import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { createCommitment, listCommitments, listCustomers, updateCommitmentStatus } from "../api/generated/sdk.gen";
import {
  Card,
  ErrorNote,
  Nav,
  PageHeader,
  Spinner,
  StatusBadge,
  formatDateTime,
} from "../components/ui";

type Filter = "pending" | "week" | "done";

const FILTERS: { key: Filter; label: string; query: Record<string, unknown> }[] = [
  { key: "pending", label: "Pendentes", query: { status: "pending" } },
  { key: "week", label: "Próximos 7 dias", query: { upcoming_days: 7, status: "pending" } },
  { key: "done", label: "Concluídos", query: { status: "done" } },
];

const waLink = (phone: string) => {
  const digits = phone.replace(/\D/g, "");
  const withCountry = digits.length <= 11 && !digits.startsWith("55") ? `55${digits}` : digits;
  return `https://wa.me/${withCountry}`;
};

const CommitmentsPage = () => {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<Filter>("pending");
  const [commitmentForm, setCommitmentForm] = useState({
    customer_id: "",
    description: "",
    promised_at: "",
  });

  const activeFilter = FILTERS.find((entry) => entry.key === filter)!;
  const commitments = useQuery({
    queryKey: ["commitments", filter],
    queryFn: () =>
      listCommitments({
        query: { ...activeFilter.query, limit: 200 },
      }).then((r) => r.data!),
  });

  const customers = useQuery({
    queryKey: ["customers"],
    queryFn: () => listCustomers({ query: { limit: 200 } }).then((r) => r.data!),
  });

  const createCommitmentMutation = useMutation({
    mutationFn: () =>
      createCommitment({
        body: {
          customer_id: commitmentForm.customer_id,
          description: commitmentForm.description,
          promised_at: new Date(commitmentForm.promised_at).toISOString(),
        },
      }),
    onSuccess: () => {
      setCommitmentForm({ customer_id: "", description: "", promised_at: "" });
      void queryClient.invalidateQueries({ queryKey: ["commitments"] });
      void queryClient.invalidateQueries({ queryKey: ["summary"] });
    },
  });

  const setCommitmentStatus = useMutation({
    mutationFn: ({ commitmentId, status }: { commitmentId: string; status: string }) =>
      updateCommitmentStatus({ path: { commitment_id: commitmentId }, body: { status } }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["commitments"] });
      void queryClient.invalidateQueries({ queryKey: ["summary"] });
    },
  });

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-4xl px-6 py-8">
        <PageHeader
          title="Compromissos"
          subtitle="O que os clientes prometeram nas conversas e quando lembrá-los."
        />

        <div className="mb-6 flex gap-2">
          {FILTERS.map((entry) => (
            <button
              key={entry.key}
              type="button"
              onClick={() => setFilter(entry.key)}
              className={`rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
                filter === entry.key
                  ? "bg-slate-900 text-white"
                  : "bg-white text-slate-600 border border-slate-300 hover:bg-slate-50"
              }`}
            >
              {entry.label}
            </button>
          ))}
        </div>

        <Card className="mb-6">
          <h2 className="mb-4 text-lg font-semibold text-slate-900">Novo compromisso</h2>
          <form
            className="grid gap-3 sm:grid-cols-[1fr_1fr_auto_auto]"
            onSubmit={(event) => {
              event.preventDefault();
              createCommitmentMutation.mutate();
            }}
          >
            <select
              required
              value={commitmentForm.customer_id}
              onChange={(event) =>
                setCommitmentForm({ ...commitmentForm, customer_id: event.target.value })
              }
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            >
              <option value="">Selecione o cliente…</option>
              {(customers.data?.items ?? []).map((customer) => (
                <option key={customer.id} value={customer.id}>
                  {customer.name ?? customer.business_name ?? customer.phone}
                </option>
              ))}
            </select>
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
                !commitmentForm.customer_id ||
                !commitmentForm.description ||
                !commitmentForm.promised_at
              }
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
            >
              {createCommitmentMutation.isPending ? "Adicionando…" : "Adicionar"}
            </button>
            {createCommitmentMutation.isError ? (
              <div className="sm:col-span-4">
                <ErrorNote error={createCommitmentMutation.error} />
              </div>
            ) : null}
          </form>
        </Card>

        {commitments.isLoading ? (
          <Spinner />
        ) : commitments.isError ? (
          <ErrorNote error={commitments.error} />
        ) : commitments.data && commitments.data.items.length > 0 ? (
          <ul className="flex flex-col gap-3">
            {commitments.data.items.map((commitment) => (
              <li key={commitment.id}>
                <Card className="flex flex-wrap items-center gap-3 py-4">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-slate-900">{commitment.description}</p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {formatDateTime(commitment.promised_at)}
                      {commitment.reminded_at
                        ? ` · lembrete enviado ${formatDateTime(commitment.reminded_at)}`
                        : " · lembrete agendado"}
                      {" · "}
                      <Link
                        to="/clientes/$id"
                        params={{ id: commitment.customer_id }}
                        className="hover:underline"
                      >
                        ver cliente
                      </Link>
                      {commitment.customer_phone ? (
                        <>
                          {" · "}
                          <a
                            href={waLink(commitment.customer_phone)}
                            target="_blank"
                            rel="noreferrer"
                            className="text-emerald-700 hover:underline"
                          >
                            WhatsApp
                          </a>
                        </>
                      ) : null}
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
                </Card>
              </li>
            ))}
          </ul>
        ) : (
          <Card>
            <p className="text-center text-sm text-slate-500">
              Nada por aqui. Quando um cliente prometer algo na conversa, o agente registra
              automaticamente.
            </p>
          </Card>
        )}
      </main>
    </>
  );
};

export const Route = createFileRoute("/compromissos")({
  component: CommitmentsPage,
});
