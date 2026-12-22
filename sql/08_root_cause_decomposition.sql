-- 08_root_cause_decomposition.sql
-- Business question: did conversion fall because the leads changed, or because the handling changed?
-- Method: mix/rate decomposition with midpoint weights, so the parts add up exactly with no residual.

-- name: q12_channel_mix_vs_rate
WITH c AS (
    SELECT channel, created_quarter AS q, count(*)::numeric AS n, avg(is_paid::int) AS r FROM mart.lead_funnel
    WHERE created_quarter IN ('2025-Q3', '2026-Q3') GROUP BY 1, 2),
s AS (SELECT channel, q, r, n / sum(n) OVER (PARTITION BY q) AS share FROM c),
p AS (SELECT a.channel, a.share AS s0, b.share AS s1, a.r AS r0, b.r AS r1 FROM s a JOIN s b USING (channel) WHERE a.q = '2025-Q3' AND b.q = '2026-Q3'),
t AS (SELECT sum(s0 * r0) AS tot0, sum(s1 * r1) AS tot1 FROM p)
SELECT channel, round(100 * s0, 1) AS share_q3_2025_pct, round(100 * s1, 1) AS share_q3_2026_pct, round(100 * r0, 2) AS paid_q3_2025_pct, round(100 * r1, 2) AS paid_q3_2026_pct,
       round(100 * (s1 - s0) * ((r0 + r1) / 2 - (tot0 + tot1) / 2), 3) AS mix_effect_pp, round(100 * (r1 - r0) * (s0 + s1) / 2, 3) AS rate_effect_pp
FROM p CROSS JOIN t
UNION ALL
SELECT 'TOTAL', 100, 100, round(100 * min(tot0), 2), round(100 * min(tot1), 2),
       round(100 * sum((s1 - s0) * ((r0 + r1) / 2 - (tot0 + tot1) / 2)), 3), round(100 * sum((r1 - r0) * (s0 + s1) / 2), 3)
FROM p CROSS JOIN t ORDER BY 1;

-- name: q13_joint_decomposition
-- Splits the lead-to-BOOKED change into: channel mix, response-time mix (inside channel), and everything else.
-- Booked is used because q02 shows the loss sits before the trial, and it is far less noisy than paid.
WITH f AS (SELECT channel, response_band, created_quarter AS q, is_booked::int AS y FROM mart.lead_funnel WHERE created_quarter IN ('2025-Q3', '2026-Q3') AND response_band <> '8 Time unknown'),
cs AS (SELECT channel, q, count(*)::numeric / sum(count(*)) OVER (PARTITION BY q) AS cshare FROM f GROUP BY 1, 2),
bs AS (SELECT channel, response_band, q, count(*)::numeric / sum(count(*)) OVER (PARTITION BY channel, q) AS bshare, avg(y) AS r FROM f GROUP BY 1, 2, 3),
g AS (
    SELECT coalesce(a.channel, b.channel) AS channel, coalesce(a.response_band, b.response_band) AS band,
           coalesce(a.bshare, 0) AS b0, coalesce(b.bshare, 0) AS b1, coalesce(a.r, b.r) AS r0, coalesce(b.r, a.r) AS r1
    FROM (SELECT * FROM bs WHERE q = '2025-Q3') a FULL JOIN (SELECT * FROM bs WHERE q = '2026-Q3') b ON a.channel = b.channel AND a.response_band = b.response_band),
ch AS (
    SELECT g.channel, max(c0.cshare) AS c0, max(c1.cshare) AS c1, sum(b0 * r0) AS cr0, sum(b1 * r1) AS cr1,
           sum((b1 - b0) * (r0 + r1) / 2) AS band_mix, sum((r1 - r0) * (b0 + b1) / 2) AS band_rate
    FROM g JOIN cs c0 ON c0.channel = g.channel AND c0.q = '2025-Q3' JOIN cs c1 ON c1.channel = g.channel AND c1.q = '2026-Q3' GROUP BY g.channel),
e AS (
    SELECT sum(c0 * cr0) AS tot0, sum(c1 * cr1) AS tot1, sum((c1 - c0) * (cr0 + cr1) / 2) AS channel_mix,
           sum((c0 + c1) / 2 * band_mix) AS response_mix, sum((c0 + c1) / 2 * band_rate) AS other_rate FROM ch)
SELECT driver, round(100 * effect, 2) AS effect_pp, round(100 * effect / (tot1 - tot0), 1) AS share_of_decline_pct
FROM e CROSS JOIN LATERAL (VALUES (1, 'More leads in slow response bands', response_mix), (2, 'Channel mix (more Paid Social)', channel_mix),
      (3, 'Other change inside the same channel and band', other_rate), (4, 'Total change in lead-to-booked', tot1 - tot0)) v(o, driver, effect) ORDER BY o;
