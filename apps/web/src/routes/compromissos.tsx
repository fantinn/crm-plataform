import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { listCommitments, updateCommitmentStatus } from "../api/generated/sdk.gen";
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

const CommitmentsPage = () => {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<Filter>("pending");

  const activeFilter = FILTERS.find((entry) => entry.key === filter)!;
  const commitments = useQuery({
    queryKey: ["commitments", filter],
    queryFn: () =>
      listCommitments({
        query: { ...activeFilter.query, limit: 200 },
      }).then((r) => r.data!),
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
