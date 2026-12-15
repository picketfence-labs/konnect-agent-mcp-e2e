import type { ValidationDescriptor } from './runtime-controls.mjs';
export type ValidationStage = 'S0' | 'S1' | 'S2' | 'S3' | 'reserve' | 'P5_OPUS' | 'P5_GEMINI' | 'SHOW';
export interface StageCheckpoint { attempts: number; spent_usd: number; reserved_usd: number; stopped: boolean; stage: ValidationStage | null }
export interface StageLedgerConfig { directory: string; runId: string }
export interface StageGrantAllocation {
  descriptor: ValidationDescriptor;
  stage: ValidationStage;
  checkpoint: StageCheckpoint;
  grant_file: string;
  grant_sha256: string;
  state: 'reserved' | 'issued';
}
export interface StageLedgerSnapshot {
  schema: 'e2e.stage-ledger/v1';
  origin_sha256: string;
  run_id: string;
  stopped: boolean;
  grants: StageGrantAllocation[];
  allocated_requests: number | null;
  allocated_usd: number | null;
  role_requests: Record<string, number>;
}
export function validationStageSequence(role: string, firstStage?: ValidationStage | null): ValidationStage[];
export function validationStageCostProfile(stage: ValidationStage): 'gemini-flash' | 'opus-5-5-ceiling' | null;
export function validationStageLimits(stage: ValidationStage, role: string): { max_requests: number | null; max_usd: number | null };
export function initializeStageLedger(config: StageLedgerConfig): StageLedgerSnapshot;
export function stageLedgerSnapshot(config: StageLedgerConfig): StageLedgerSnapshot;
/** Operator explicitly reserves the entire ceiling before issuing a private grant. No refund/reset. */
export function issueStageGrant(config: StageLedgerConfig & {
  descriptor: ValidationDescriptor; checkpoint: StageCheckpoint; stage: ValidationStage; grantFile: string; expiresAt: number; now?: number;
  costProfile?: 'gemini-flash' | 'opus-5-5-ceiling';
}): { state: 'issued'; grant_sha256: string; descriptor: ValidationDescriptor; expires_at: number };
export function stopStageLedger(config: StageLedgerConfig): { stopped: true };
