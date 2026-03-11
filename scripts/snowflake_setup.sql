-- ============================================================
-- SoloForge — Snowflake Schema Setup
-- Database: SOLOFORGE  |  Schema: PUBLIC
-- Run once to create all tables. Idempotent (CREATE OR REPLACE).
-- ============================================================

USE DATABASE SOLOFORGE;
USE SCHEMA PUBLIC;

-- ─── LEADS ──────────────────────────────────────────────────
-- All leads from every source (gmail, website, linkedin).
-- Unified schema: one row per detected lead.
CREATE OR REPLACE TABLE LEADS (
    lead_id         VARCHAR(64)   PRIMARY KEY,
    source          VARCHAR(20)   NOT NULL,       -- gmail | website | linkedin
    name            VARCHAR(200)  NOT NULL,
    company         VARCHAR(200),
    email           VARCHAR(200),
    title           VARCHAR(200),
    linkedin_url    VARCHAR(500),
    industry        VARCHAR(200),
    intent_score    NUMBER(3,0)   DEFAULT 0,      -- 1-10
    lead_type       VARCHAR(20)   DEFAULT 'warm', -- hot | warm | cold
    action          VARCHAR(20)   DEFAULT 'nurture', -- propose | nurture | disqualify | upsell
    is_past_client  BOOLEAN       DEFAULT FALSE,
    days_since_contact NUMBER(5,0) DEFAULT 0,
    status          VARCHAR(20)   DEFAULT 'active', -- active | stale | closed
    raw_message     VARCHAR(5000),
    detection_metadata VARIANT,                    -- JSON: urgency_signals, budget_signals, scoring_breakdown, etc.
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── PROPOSALS ──────────────────────────────────────────────
CREATE OR REPLACE TABLE PROPOSALS (
    id              VARCHAR(64)   PRIMARY KEY,
    lead_name       VARCHAR(200)  NOT NULL,
    company         VARCHAR(200),
    lead_email      VARCHAR(200),
    price           NUMBER(12,2)  NOT NULL,
    status          VARCHAR(20)   DEFAULT 'draft', -- draft | sent | accepted | rejected
    scope_summary   VARCHAR(2000),
    deliverables    VARIANT,                       -- JSON array of strings
    timeline_weeks  NUMBER(4,0),
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── INVOICES ───────────────────────────────────────────────
CREATE OR REPLACE TABLE INVOICES (
    id              VARCHAR(64)   PRIMARY KEY,
    lead_name       VARCHAR(200)  NOT NULL,
    company         VARCHAR(200),
    lead_email      VARCHAR(200),
    amount          NUMBER(12,2)  NOT NULL,
    currency        VARCHAR(10)   DEFAULT 'USD',
    status          VARCHAR(20)   DEFAULT 'draft', -- draft | sent | paid | overdue | cancelled
    scope_summary   VARCHAR(2000),
    skyfire_invoice_id VARCHAR(100),
    payment_url     VARCHAR(500),
    human_approved  BOOLEAN       DEFAULT FALSE,
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    sent_at         TIMESTAMP_NTZ,
    paid_at         TIMESTAMP_NTZ
);

-- ─── DOSSIERS ───────────────────────────────────────────────
-- Research dossiers built by the Lead Researcher agent.
CREATE OR REPLACE TABLE DOSSIERS (
    lead_id         VARCHAR(64),
    source          VARCHAR(20),
    name            VARCHAR(200)  NOT NULL,
    company         VARCHAR(200),
    role            VARCHAR(200),
    email           VARCHAR(200),
    linkedin_url    VARCHAR(500),
    industry        VARCHAR(200),
    company_size    VARCHAR(100),
    pain_points     VARIANT,                       -- JSON array of strings
    recent_activity VARIANT,                       -- JSON array of strings
    budget_signals  VARCHAR(1000),
    competitor_tools VARIANT,                      -- JSON array of strings
    data_sources    VARIANT,                       -- JSON array of strings
    confidence_score NUMBER(3,2)  DEFAULT 0.0,     -- 0.00 - 1.00
    raw_input       VARCHAR(2000),
    extended_dossier VARIANT,                      -- Full nested dossier JSON
    researched_at   TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── ROUTING_DECISIONS ──────────────────────────────────────
-- Lead Router output: how each lead was classified and routed.
CREATE OR REPLACE TABLE ROUTING_DECISIONS (
    lead_id         VARCHAR(64)   NOT NULL,
    source          VARCHAR(20),
    contact_name    VARCHAR(200),
    company         VARCHAR(200),
    intent_score    NUMBER(3,0),
    estimated_deal_value VARCHAR(100),
    is_past_client  BOOLEAN       DEFAULT FALSE,
    action          VARCHAR(20)   NOT NULL,        -- propose | nurture | disqualify | upsell
    priority        VARCHAR(20),                   -- high | medium | low
    sla             VARCHAR(200),
    assigned_to     VARCHAR(50),
    notes           VARCHAR(2000),
    rule_matched    VARCHAR(1000),
    nurture_schedule VARIANT,                      -- JSON: 3-touch email schedule
    upsell_context  VARIANT,                       -- JSON: prior engagements, LTV, etc.
    routed_at       TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── AGENT_LOGS ─────────────────────────────────────────────
-- Runtime logs from all agents during pipeline execution.
CREATE OR REPLACE TABLE AGENT_LOGS (
    id              VARCHAR(64)   DEFAULT UUID_STRING(),
    agent           VARCHAR(100)  NOT NULL,
    action          VARCHAR(100),
    message         VARCHAR(5000),
    metadata        VARIANT,                       -- Optional JSON payload
    created_at      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── PIPELINE_HEALTH ────────────────────────────────────────
-- Snapshot of pipeline metrics after each run.
CREATE OR REPLACE TABLE PIPELINE_HEALTH (
    run_id          VARCHAR(64)   DEFAULT UUID_STRING(),
    total_leads     NUMBER(5,0),
    propose_count   NUMBER(5,0),
    nurture_count   NUMBER(5,0),
    disqualify_count NUMBER(5,0),
    upsell_count    NUMBER(5,0),
    total_pipeline_value NUMBER(12,2),
    total_invoiced  NUMBER(12,2),
    total_paid      NUMBER(12,2),
    total_outstanding NUMBER(12,2),
    close_rate      NUMBER(5,4),
    snapshot_at     TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ─── Indexes for common queries ─────────────────────────────
-- (Snowflake uses micro-partitioning, but clustering helps large scans)

-- Leads by source and action
ALTER TABLE LEADS CLUSTER BY (source, action);

-- Invoices by status
ALTER TABLE INVOICES CLUSTER BY (status);

-- Routing by action type
ALTER TABLE ROUTING_DECISIONS CLUSTER BY (action);
