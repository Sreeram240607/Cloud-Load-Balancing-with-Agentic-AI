"""Dashboard HTML for the Dynamic Cloud Load Balancer."""

DASHBOARD_HTML = r"""
<!DOCTYPE html>

<html>

<head>

    <title>Dynamic Cloud Load Balancer</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            min-height: 100vh;
            padding: 30px 20px;
            font-family: Inter, "Segoe UI", Arial, sans-serif;
            background:
                radial-gradient(ellipse at top left, rgba(37, 99, 235, .22), transparent 42%),
                #0b1120;
            color: #e5edf8;
        }

        .container {
            width: min(100%, 1320px);
            margin: 0 auto;
            padding: clamp(20px, 4vw, 42px);
            background: rgba(11, 18, 32, .92);
            border: 1px solid rgba(148, 163, 184, .13);
            border-radius: 22px;
            box-shadow: 0 26px 80px rgba(0, 0, 0, .38);
        }

        h1 {
            margin: 0 0 10px;
            text-align: center;
            color: #f8fafc;
            font-size: clamp(1.65rem, 3vw, 2.35rem);
            line-height: 1.25;
            letter-spacing: -.035em;
        }

        .dashboard-subtitle {
            margin: 0 0 36px;
            color: #94a3b8;
            text-align: center;
            font-size: .95rem;
        }

        .theme-toggle-wrap {
            display: flex;
            align-items: center;
            justify-content: flex-end;
            gap: 8px;
            margin: -20px 0 18px;
        }

        .theme-toggle {
            padding: 9px 13px;
            color: #eaf2ff;
            background: linear-gradient(135deg, #263b5c, #35265e);
            border: 1px solid rgba(129, 151, 255, .34);
            border-radius: 12px;
            font: inherit;
            font-size: .82rem;
            font-weight: 650;
            cursor: pointer;
            box-shadow: 0 6px 18px rgba(37, 99, 235, .16);
            transition: transform .18s ease, box-shadow .18s ease, background .18s ease, border-color .18s ease;
        }

        .theme-toggle:hover {
            color: #fff;
            background: linear-gradient(135deg, #2563eb, #7c3aed);
            border-color: #a5b4fc;
            transform: translateY(-1px);
            box-shadow: 0 9px 24px rgba(59, 130, 246, .24);
        }

        .theme-toggle:focus-visible {
            outline: 2px solid #7dd3fc;
            outline-offset: 2px;
        }

        body.dark-theme {
            background:
                radial-gradient(ellipse at 12% 0%, rgba(16, 185, 129, .16), transparent 38%),
                radial-gradient(ellipse at 92% 12%, rgba(13, 148, 136, .14), transparent 32%),
                #0b1720;
            color: #e5edf8;
        }

        body.white-theme {
            background:
                radial-gradient(ellipse at 8% 0%, rgba(16, 185, 129, .13), transparent 38%),
                radial-gradient(ellipse at 92% 8%, rgba(13, 148, 136, .10), transparent 34%),
                #f4fbf8;
            color: #18332d;
        }

        body.dark-theme .container,
        body.dark-theme .dashboard-tabs,
        body.dark-theme table,
        body.dark-theme .resource-table tr:not(:first-child),
        body.dark-theme .traffic-cards tr,
        body.dark-theme .profile-cards tr,
        body.dark-theme .decision-summary tr,
        body.dark-theme .sla-cards tr,
        body.dark-theme .memory-summary tr,
        body.dark-theme .theme-toggle {
            background: #111c30;
            border-color: #293a56;
            box-shadow: none;
        }

        body.dark-theme .dashboard-tabs {
            background: rgba(15, 25, 43, .97);
        }

        body.dark-theme .dashboard-tab[aria-selected="true"],
        body.dark-theme .dashboard-tab:hover,
        body.dark-theme .theme-toggle[aria-pressed="true"] {
            color: #fff;
            background: linear-gradient(135deg, #047857, #0f766e);
            border-color: #34d399;
        }

        body.dark-theme h1,
        body.dark-theme h2,
        body.dark-theme .value,
        body.dark-theme td,
        body.dark-theme .resource-table td,
        body.dark-theme .dashboard-tab,
        body.dark-theme .theme-toggle {
            color: #f5f5f5;
        }

        body.dark-theme .dashboard-subtitle,
        body.dark-theme .label,
        body.dark-theme .traffic-cards .label,
        body.dark-theme .profile-cards .label,
        body.dark-theme .decision-summary .label,
        body.dark-theme .sla-cards .label,
        body.dark-theme .memory-summary .label,
        body.dark-theme .resource-table td:nth-child(n+2)::before,
        body.dark-theme .footer {
            color: #9fb0c9;
        }

        body.dark-theme th {
            color: #dbeafe;
            background: #1b2a43;
            border-color: #344563;
        }

        body.dark-theme td,
        body.dark-theme .resource-table td,
        body.dark-theme .resource-table td:first-child {
            border-color: #293a56;
        }

        body.dark-theme .server,
        body.dark-theme .profile,
        body.dark-theme .decision-highlight,
        body.dark-theme .memory-highlight,
        body.dark-theme .sla-met,
        body.dark-theme .sla-violated,
        body.dark-theme .healthy,
        body.dark-theme .unhealthy,
        body.dark-theme .score-healthy,
        body.dark-theme .resource-table td:first-child {
            color: #b9d5ff;
        }

        body.white-theme .container {
            background: rgba(255, 255, 255, .94);
            border-color: #d7eee5;
            box-shadow: 0 24px 70px rgba(15, 118, 110, .10);
        }

        body.white-theme .dashboard-tabs,
        body.white-theme table {
            background: rgba(255, 255, 255, .86);
            border-color: #d6e9e2;
            box-shadow: 0 8px 24px rgba(15, 118, 110, .05);
        }

        body.white-theme .resource-table tr:not(:first-child),
        body.white-theme .traffic-cards tr,
        body.white-theme .profile-cards tr,
        body.white-theme .decision-summary tr,
        body.white-theme .sla-cards tr,
        body.white-theme .memory-summary tr {
            background: linear-gradient(145deg, #ffffff, #ecfdf5);
            border-color: #ccebdd;
            box-shadow: 0 5px 18px rgba(16, 185, 129, .055);
        }

        body.white-theme .theme-toggle {
            color: #065f46;
            background: linear-gradient(135deg, #ecfdf5, #d1fae5);
            border-color: #a7f3d0;
            box-shadow: 0 5px 16px rgba(16, 185, 129, .12);
        }

        body.white-theme .theme-toggle:hover {
            color: #ffffff;
            background: linear-gradient(135deg, #059669, #0f766e);
            border-color: #059669;
            box-shadow: 0 9px 24px rgba(16, 185, 129, .24);
        }

        body.white-theme .dashboard-tab { color: #42665c; }

        body.white-theme .dashboard-tab[aria-selected="true"] {
            color: #065f46;
            background: linear-gradient(135deg, #d1fae5, #ccfbf1);
            border-color: #6ee7b7;
            box-shadow: inset 0 1px rgba(255, 255, 255, .8), 0 4px 12px rgba(16, 185, 129, .08);
        }

        body.white-theme .dashboard-tab:hover {
            color: #047857;
            background: #ecfdf5;
            border-color: #a7f3d0;
            box-shadow: 0 5px 16px rgba(16, 185, 129, .10);
            transform: translateY(-1px);
        }

        body.white-theme h1 { color: #123c32; }

        body.white-theme h2 {
            color: #0f766e;
            border-color: #d9eee6;
        }

        body.white-theme .value,
        body.white-theme td,
        body.white-theme .resource-table td { color: #18332d; }

        body.white-theme .dashboard-subtitle,
        body.white-theme .label,
        body.white-theme .traffic-cards .label,
        body.white-theme .profile-cards .label,
        body.white-theme .decision-summary .label,
        body.white-theme .sla-cards .label,
        body.white-theme .memory-summary .label,
        body.white-theme .resource-table td:nth-child(n+2)::before,
        body.white-theme .footer { color: #55756b; }

        body.white-theme th {
            color: #0f766e;
            background: linear-gradient(135deg, #ecfdf5, #e0f2fe);
            border-color: #ccebdd;
        }

        body.white-theme td,
        body.white-theme .resource-table td,
        body.white-theme .resource-table td:first-child { border-color: #dceee7; }

        body.white-theme .server,
        body.white-theme .profile,
        body.white-theme .decision-highlight,
        body.white-theme .memory-highlight,
        body.white-theme .score-healthy { color: #0f766e; }

        body.white-theme .healthy,
        body.white-theme .sla-met { color: #047857; }

        body.white-theme .unhealthy,
        body.white-theme .sla-violated { color: #dc2626; }

        body.white-theme .traffic-cards tr:hover,
        body.white-theme .profile-cards tr:hover,
        body.white-theme .decision-summary tr:hover,
        body.white-theme .sla-cards tr:hover,
        body.white-theme .memory-summary tr:hover,
        body.white-theme .resource-table tr:not(:first-child):hover {
            background: linear-gradient(145deg, #ffffff, #d1fae5);
            border-color: #6ee7b7;
            box-shadow: 0 10px 24px rgba(16, 185, 129, .13);
        }

        .dashboard-tabs {
            position: sticky;
            top: 12px;
            z-index: 5;
            display: flex;
            overflow-x: auto;
            gap: 8px;
            margin: 0 0 26px;
            padding: 8px;
            background: rgba(15, 23, 42, .96);
            border: 1px solid rgba(148, 163, 184, .18);
            border-radius: 15px;
            box-shadow: 0 12px 28px rgba(0, 0, 0, .24);
            backdrop-filter: blur(14px);
        }

        .dashboard-tab {
            flex: 1;
            min-width: 0;
            padding: 12px 14px;
            color: #aebed2;
            background: transparent;
            border: 1px solid transparent;
            border-radius: 999px;
            font: inherit;
            font-size: .9rem;
            font-weight: 650;
            cursor: pointer;
            transition: color .18s ease, background .18s ease, border-color .18s ease;
        }

        .dashboard-tab:hover {
            color: #ffffff;
            background: rgba(71, 85, 125, .42);
        }

        .dashboard-tab[aria-selected="true"] {
            color: #eff6ff;
            background: linear-gradient(135deg, rgba(16, 185, 129, .25), rgba(13, 148, 136, .18));
            border-color: rgba(52, 211, 153, .42);
            box-shadow: inset 0 1px rgba(255, 255, 255, .06);
        }

        .dashboard-tab:focus-visible {
            outline: 2px solid #7dd3fc;
            outline-offset: 2px;
        }

        .tab-panel[hidden] {
            display: none;
        }

        .tab-panel h2:first-child {
            margin-top: 0;
        }

        .tab-panel > h2:not(:first-child) {
            margin-top: 32px;
        }

        h2 {
            margin: 34px 0 0;
            padding: 0 0 11px;
            color: #bfdbfe;
            border-bottom: 1px solid rgba(148, 163, 184, .2);
            font-size: 1.15rem;
            font-weight: 650;
            letter-spacing: .01em;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin: 16px 0 0;
            background: rgba(30, 41, 59, .58);
            border: 1px solid rgba(148, 163, 184, .14);
            border-radius: 14px;
            overflow: hidden;
        }

        th {
            padding: 13px 16px;
            background: rgba(51, 65, 85, .58);
            border-bottom: 1px solid rgba(148, 163, 184, .22);
            color: #bfdbfe;
            font-size: .78rem;
            font-weight: 700;
            letter-spacing: .065em;
            text-align: center;
            text-transform: uppercase;
            white-space: nowrap;
        }

        td {
            padding: 13px 16px;
            border-bottom: 1px solid rgba(148, 163, 184, .12);
            color: #e2e8f0;
            font-size: .93rem;
            line-height: 1.45;
        }

        tr:last-child td {
            border-bottom: 0;
        }

        tbody tr:hover,
        table tr:hover {
            background: rgba(59, 130, 246, .07);
        }

        .label {
            color: #aebed2;
            font-weight: 600;
        }

        .value {
            text-align: right;
            color: #f8fafc;
            font-weight: 650;
            font-variant-numeric: tabular-nums;
        }

        .server {
            color: #86efac;
            font-weight: 650;
        }

        .profile {
            color: #7dd3fc;
            font-weight: 650;
        }

        .resource-table {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 14px;
            overflow: visible;
            background: transparent;
            border: 0;
        }

        .resource-table tbody {
            display: contents;
        }

        .resource-table td,
        .resource-table th {
            text-align: center;
        }

        .resource-table tr:first-child {
            display: none;
        }

        .resource-table tr:not(:first-child) {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            align-content: start;
            padding: 14px;
            background: rgba(30, 41, 59, .72);
            border: 1px solid rgba(148, 163, 184, .16);
            border-radius: 16px;
            transition: border-color .18s ease, transform .18s ease;
        }

        .resource-table tr:not(:first-child):hover {
            border-color: rgba(96, 165, 250, .5);
            transform: translateY(-2px);
        }

        .resource-table td {
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: 5px;
            min-width: 0;
            padding: 10px 8px;
            border-bottom: 1px solid rgba(148, 163, 184, .1);
            color: #f1f5f9;
            font-size: .92rem;
            font-variant-numeric: tabular-nums;
            text-align: left;
        }

        .resource-table td:first-child {
            grid-column: 1 / -1;
            padding: 7px 8px 12px;
            border-bottom: 1px solid rgba(148, 163, 184, .2);
            color: #86efac;
            font-size: 1.05rem;
        }

        .resource-table td:nth-child(2)::before { content: "CPU"; }
        .resource-table td:nth-child(3)::before { content: "Memory"; }
        .resource-table td:nth-child(4)::before { content: "Memory usage"; }
        .resource-table td:nth-child(5)::before { content: "Active"; }
        .resource-table td:nth-child(6)::before { content: "Latency"; }
        .resource-table td:nth-child(7)::before { content: "Health"; }
        .resource-table td:nth-child(8)::before { content: "Restarts"; }

        .resource-table td:nth-child(n+2)::before {
            color: #94a3b8;
            font-size: .69rem;
            font-weight: 700;
            letter-spacing: .07em;
            text-transform: uppercase;
        }

        .healthy {
            color: #86efac;
            font-weight: 650;
        }

        .unhealthy {
            color: #fca5a5;
            font-weight: 650;
        }

        .decision-table,
        .sla-table,
        .memory-table {
            background: rgba(30, 41, 59, .58);
        }

        .overview-intro {
            margin: 12px 0 4px;
            color: #a8b7ce;
            line-height: 1.6;
            text-align: center;
        }

        .overview-cards {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 14px;
            overflow: visible;
            background: transparent;
            border: 0;
        }

        .overview-cards tbody { display: contents; }
        .overview-cards tr {
            display: flex;
            min-height: 112px;
            flex-direction: column;
            justify-content: space-between;
            padding: 18px;
            background: linear-gradient(145deg, rgba(30, 41, 59, .88), rgba(30, 41, 59, .46));
            border: 1px solid rgba(129, 151, 255, .18);
            border-radius: 16px;
            transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
        }
        .overview-cards tr:hover {
            transform: translateY(-3px);
            border-color: rgba(129, 151, 255, .55);
            box-shadow: 0 12px 28px rgba(37, 99, 235, .13);
        }
        .overview-cards td { padding: 0; border: 0; text-align: left; }
        .overview-cards .label { color: #a8b7ce; font-size: .75rem; text-transform: uppercase; letter-spacing: .06em; }
        .overview-cards .value { margin-top: 12px; text-align: left; font-size: clamp(1.15rem, 2vw, 1.65rem); overflow-wrap: anywhere; }
        body.white-theme .overview-cards tr { background: linear-gradient(145deg, #ffffff, #f1f5f9); border-color: #dbe4f0; }
        body.white-theme .overview-cards .label { color: #64748b; }
        body.white-theme .overview-intro { color: #64748b; }

        .traffic-cards,
        .profile-cards,
        .decision-summary,
        .sla-cards,
        .memory-summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
            gap: 12px;
            overflow: visible;
            background: transparent;
            border: 0;
        }

        .traffic-cards tr,
        .profile-cards tr,
        .decision-summary tr,
        .sla-cards tr,
        .memory-summary tr {
            display: flex;
            min-height: 94px;
            flex-direction: column;
            justify-content: space-between;
            padding: 15px 16px;
            background: rgba(30, 41, 59, .72);
            border: 1px solid rgba(148, 163, 184, .15);
            border-radius: 14px;
            transition: border-color .18s ease, transform .18s ease;
        }

        .traffic-cards tr:hover,
        .profile-cards tr:hover,
        .decision-summary tr:hover,
        .sla-cards tr:hover,
        .memory-summary tr:hover {
            background: rgba(30, 41, 59, .9);
            border-color: rgba(96, 165, 250, .42);
            transform: translateY(-2px);
        }

        .traffic-cards td,
        .profile-cards td,
        .decision-summary td,
        .sla-cards td,
        .memory-summary td {
            padding: 0;
            border: 0;
            text-align: left;
        }

        .traffic-cards .label,
        .profile-cards .label,
        .decision-summary .label,
        .sla-cards .label,
        .memory-summary .label {
            margin-bottom: 12px;
            color: #94a3b8;
            font-size: .73rem;
            font-weight: 700;
            letter-spacing: .065em;
            text-transform: uppercase;
        }

        .traffic-cards .value,
        .profile-cards .value,
        .decision-summary .value,
        .sla-cards .value,
        .memory-summary .value {
            color: #f8fafc;
            font-size: 1.18rem;
            overflow-wrap: anywhere;
            font-variant-numeric: tabular-nums;
            text-align: left;
        }

        .traffic-cards tr:nth-child(3) .value,
        .profile-cards .profile {
            color: #7dd3fc;
        }

        .sla-cards tr:nth-child(5) .value {
            color: #86efac;
        }

        .sla-cards tr:nth-child(6) .value {
            color: #fca5a5;
        }

        .memory-summary .memory-highlight {
            color: #d8b4fe;
        }

        .decision-highlight {
            color: #fde68a;
            font-weight: 700;
        }

        .score-healthy {
            color: #86efac;
            font-weight: 650;
        }

        .suitability-badge { display: inline-flex; align-items: center; justify-content: center; padding: 6px 11px; border: 1px solid transparent; border-radius: 999px; font-size: .78rem; font-weight: 700; white-space: nowrap; }
        .suitability-low { background: rgba(239, 68, 68, .13); border-color: rgba(248, 113, 113, .32); color: #fecaca; }
        .suitability-moderate { background: rgba(245, 158, 11, .13); border-color: rgba(251, 191, 36, .32); color: #fde68a; }
        .suitability-high { background: rgba(34, 197, 94, .13); border-color: rgba(74, 222, 128, .32); color: #bbf7d0; }
        body.dark-theme .suitability-low { background: #241010; border-color: #713737; color: #fecaca; }
        body.dark-theme .suitability-moderate { background: #261d0b; border-color: #73551c; color: #fde68a; }
        body.dark-theme .suitability-high { background: #0c2417; border-color: #245d3c; color: #bbf7d0; }
        body.white-theme .suitability-low { background: #fff1f2; border-color: #fecdd3; color: #9f1239; }
        body.white-theme .suitability-moderate { background: #fffbeb; border-color: #fde68a; color: #92400e; }
        body.white-theme .suitability-high { background: #f0fdf4; border-color: #bbf7d0; color: #166534; }

        .sla-met {
            color: #86efac;
            font-weight: 650;
        }

        .sla-violated {
            color: #fca5a5;
            font-weight: 650;
        }

        .memory-highlight {
            color: #d8b4fe;
            font-weight: 700;
        }

        .footer {
            margin-top: 34px;
            padding-top: 18px;
            border-top: 1px solid rgba(148, 163, 184, .16);
            text-align: center;
            color: #94a3b8;
            font-size: .82rem;
            letter-spacing: .025em;
        }

        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                scroll-behavior: auto !important;
                transition-duration: .01ms !important;
                animation-duration: .01ms !important;
            }
        }

        @media (max-width: 900px) {
            .resource-table {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
            .overview-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }

        @media (max-width: 600px) {
            body {
                padding: 12px;
            }

            .container {
                padding: 20px 14px;
                border-radius: 18px;
            }

            h1 {
                margin-bottom: 8px;
            }

            .dashboard-subtitle {
                margin-bottom: 28px;
            }

            .theme-toggle-wrap {
                margin: -14px 0 16px;
            }

            .theme-toggle {
                font-size: .76rem;
            }

            .dashboard-tabs {
                top: 8px;
                gap: 4px;
                margin-bottom: 20px;
                padding: 5px;
            }

            .dashboard-tab {
                flex: 0 0 auto;
                padding: 10px 12px;
                font-size: .76rem;
            }

            h2 {
                margin-top: 30px;
                font-size: 1.03rem;
            }

            td {
                padding: 11px 10px;
                font-size: .86rem;
            }

            th {
                padding: 11px 12px;
            }

            .resource-table {
                grid-template-columns: 1fr;
            }
            .overview-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }

            .traffic-cards,
            .profile-cards,
            .decision-summary,
            .sla-cards,
            .memory-summary {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }

            .traffic-cards tr,
            .profile-cards tr,
            .decision-summary tr,
            .sla-cards tr,
            .memory-summary tr {
                min-height: 88px;
                padding: 13px;
            }
        }

        @media (max-width: 380px) {
            .traffic-cards,
            .profile-cards,
            .decision-summary,
            .sla-cards,
            .memory-summary {
                grid-template-columns: 1fr;
            }
        }

    
        /* ===== Failures / Backups / Results tabs ===== */
        .dashboard-tab { flex: 1 0 auto; white-space: nowrap; }
        .state-recovering { color: #fbbf24; font-weight: 700; }
        body.white-theme .state-recovering { color: #b45309; }
        .result-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; margin-top: 16px; }
        .result-card { background: rgba(30, 41, 59, .58); border: 1px solid rgba(148, 163, 184, .14); border-radius: 14px; padding: 12px; }
        .result-card img { display: block; width: 100%; height: auto; border-radius: 8px; background: #ffffff; }
        .result-card p { margin: 10px 4px 2px; color: #aebed2; font-size: .88rem; line-height: 1.45; }
        .result-card .missing-note { display: none; color: #fbbf24; }
        .result-card.missing img { display: none; }
        .result-card.missing .missing-note { display: block; }
        body.white-theme .result-card { background: #ffffff; border-color: #dceee7; }
        body.white-theme .result-card p { color: #42665c; }
        body.white-theme .result-card .missing-note { color: #b45309; }
        @media (max-width: 420px) { .result-grid { grid-template-columns: 1fr; } }
</style>

</head>


<body class="dark-theme">


<div class="container">

    <h1>🌐 Dynamic Cloud Load Balancer Dashboard</h1>
    <p class="dashboard-subtitle">Live traffic, server health, and routing performance at a glance</p>

    <div class="dashboard-tabs" role="tablist" aria-label="Dashboard sections">
        <button class="dashboard-tab" id="overviewTab" type="button" role="tab"
                aria-controls="overviewPanel" aria-selected="true" tabindex="0">
            Overview
        </button>
        <button class="dashboard-tab" id="trafficTab" type="button" role="tab"
                aria-controls="trafficPanel" aria-selected="false" tabindex="-1">
            Traffic
        </button>
        <button class="dashboard-tab" id="serversTab" type="button" role="tab"
                aria-controls="serversPanel" aria-selected="false" tabindex="-1">
            Servers
        </button>
        <button class="dashboard-tab" id="routingTab" type="button" role="tab"
                aria-controls="routingPanel" aria-selected="false" tabindex="-1">
            Routing
        </button>
        <button class="dashboard-tab" id="slaTab" type="button" role="tab"
                aria-controls="slaPanel" aria-selected="false" tabindex="-1">
            SLA
        </button>
        <button class="dashboard-tab" id="memoryTab" type="button" role="tab"
                aria-controls="memoryPanel" aria-selected="false" tabindex="-1">
            Memory
        </button>
        <button class="dashboard-tab" id="failuresTab" type="button" role="tab"
                aria-controls="failuresPanel" aria-selected="false" tabindex="-1">
            Failures
        </button>
        <button class="dashboard-tab" id="backupsTab" type="button" role="tab"
                aria-controls="backupsPanel" aria-selected="false" tabindex="-1">
            Backups
        </button>
        <button class="dashboard-tab" id="resultsTab" type="button" role="tab"
                aria-controls="resultsPanel" aria-selected="false" tabindex="-1">
            Results
        </button>
    </div>
    <div class="theme-toggle-wrap">
        <button class="theme-toggle" id="themeToggle" type="button" aria-pressed="false" aria-label="Switch color theme">
            ☀️ Switch to light mode
        </button>
    </div>

    <section class="tab-panel" id="overviewPanel" role="tabpanel" aria-labelledby="overviewTab" tabindex="0">
        <h2>✨ System Overview</h2>
        <p class="overview-intro">A quick snapshot of traffic, routing, and SLA performance. Open the tabs above for detailed metrics.</p>
        <table class="overview-cards">
            <tr><td class="label">Requests Processed</td><td class="value" id="overviewTotalRequests">0</td></tr>
            <tr><td class="label">Active Requests</td><td class="value" id="overviewActiveRequests">0</td></tr>
            <tr><td class="label">Request Rate</td><td class="value" id="overviewRequestRate">0 req/s</td></tr>
            <tr><td class="label">SLA Compliance</td><td class="value" id="overviewSlaCompliance">0%</td></tr>
            <tr><td class="label">Average Latency</td><td class="value" id="overviewAverageLatency">0 ms</td></tr>
            <tr><td class="label">Current Selected Server</td><td class="value decision-highlight" id="overviewSelectedServer">-</td></tr>
        </table>
    </section>

    <section class="tab-panel" id="trafficPanel" role="tabpanel" aria-labelledby="trafficTab" tabindex="0" hidden>
    <!-- ================================================= -->
    <!-- TRAFFIC COLLECTOR -->
    <!-- ================================================= -->

    <h2>📊 Traffic Collector</h2>

    <table class="traffic-cards">

        <tr>
            <td class="label">Last Request</td>
            <td class="value" id="requestId">-</td>
        </tr>

        <tr>
            <td class="label">HTTP Method</td>
            <td class="value" id="method">-</td>
        </tr>

        <tr>
            <td class="label">Endpoint</td>
            <td class="value server" id="endpoint">-</td>
        </tr>

        <tr>
            <td class="label">Payload Size</td>
            <td class="value" id="payload">-</td>
        </tr>

        <tr>
            <td class="label">Request Rate</td>
            <td class="value" id="rate">-</td>
        </tr>

        <tr>
            <td class="label">Active Requests</td>
            <td class="value" id="active">-</td>
        </tr>

        <tr>
            <td class="label">Total Requests Processed</td>
            <td class="value" id="totalRequests">0</td>
        </tr>

    </table>


    <!-- ================================================= -->
    <!-- TRAFFIC PROFILING AGENT -->
    <!-- ================================================= -->

    <h2>🧠 Traffic Profiling Agent</h2>

    <table class="profile-cards">

        <tr>
            <td class="label">Workload Type</td>
            <td class="value profile" id="workloadType">-</td>
        </tr>

        <tr>
            <td class="label">Traffic Profile State</td>
            <td class="value profile" id="trafficState">-</td>
        </tr>

        <tr>
            <td class="label">Rate Variance</td>
            <td class="value profile" id="rateVariance">-</td>
        </tr>

    </table>

    </section>

    <section class="tab-panel" id="serversPanel" role="tabpanel" aria-labelledby="serversTab" tabindex="0" hidden>
    <!-- ================================================= -->
    <!-- RESOURCE MONITORING AGENT -->
    <!-- ================================================= -->

    <h2>🖥️ Resource Monitoring Agent</h2>

    <table class="resource-table">

        <tr>

            <th>Server</th>
            <th>CPU</th>
            <th>Memory</th>
            <th>Memory Usage</th>
            <th>Active</th>
            <th>Latency</th>
            <th>Health</th>
            <th>Restarts</th>

        </tr>


        <!-- SERVER 1 -->

        <tr>

            <td class="server">Server 1</td>

            <td id="cpu1">-</td>

            <td id="memory1">-</td>

            <td id="memoryUsage1">-</td>

            <td id="active1">-</td>

            <td id="latency1">-</td>

            <td id="health1">-</td>

            <td id="restart1">-</td>

        </tr>


        <!-- SERVER 2 -->

        <tr>

            <td class="server">Server 2</td>

            <td id="cpu2">-</td>

            <td id="memory2">-</td>

            <td id="memoryUsage2">-</td>

            <td id="active2">-</td>

            <td id="latency2">-</td>

            <td id="health2">-</td>

            <td id="restart2">-</td>

        </tr>


        <!-- SERVER 3 -->

        <tr>

            <td class="server">Server 3</td>

            <td id="cpu3">-</td>

            <td id="memory3">-</td>

            <td id="memoryUsage3">-</td>

            <td id="active3">-</td>

            <td id="latency3">-</td>

            <td id="health3">-</td>

            <td id="restart3">-</td>

        </tr>

    </table>

    </section>

    <section class="tab-panel" id="routingPanel" role="tabpanel" aria-labelledby="routingTab" tabindex="0" hidden>
    <!-- ================================================= -->
    <!-- DECISION / ROUTING AGENT -->
    <!-- ================================================= -->

    <h2>🤖 Decision / Routing Agent</h2>

    <table class="decision-summary">

        <tr>
            <td class="label">Selected Server</td>
            <td class="value decision-highlight" id="selectedServer">-</td>
        </tr>

        <tr>
            <td class="label">Selected Score</td>
            <td class="value decision-highlight" id="selectedScore">-</td>
        </tr>

        <tr>
            <td class="label">Decision Status</td>
            <td class="value" id="decisionStatus">-</td>
        </tr>

    </table>


    <table class="decision-table">

        <tr>
            <th>Server</th>
            <th>Decision Score</th>
            <th>Health Status</th>
            <th>Routing Suitability</th>
        </tr>

        <tr>
            <td class="server">Server 1</td>
            <td id="decisionScore1">-</td>
            <td id="decisionStatus1">-</td>
            <td><span class="suitability-badge" id="decisionSuitability1">-</span></td>
        </tr>

        <tr>
            <td class="server">Server 2</td>
            <td id="decisionScore2">-</td>
            <td id="decisionStatus2">-</td>
            <td><span class="suitability-badge" id="decisionSuitability2">-</span></td>
        </tr>

        <tr>
            <td class="server">Server 3</td>
            <td id="decisionScore3">-</td>
            <td id="decisionStatus3">-</td>
            <td><span class="suitability-badge" id="decisionSuitability3">-</span></td>
        </tr>

    </table>

    </section>

    <section class="tab-panel" id="slaPanel" role="tabpanel" aria-labelledby="slaTab" tabindex="0" hidden>
    <!-- ================================================= -->
    <!-- SLA REFLECTION AGENT -->
    <!-- ================================================= -->

    <h2>📈 SLA Reflection Agent</h2>

    <table class="sla-table sla-cards">

        <tr>
            <td class="label">SLA Limit</td>
            <td class="value" id="slaLimit">-</td>
        </tr>

        <tr>
            <td class="label">Last Actual Latency</td>
            <td class="value" id="lastActualLatency">-</td>
        </tr>

        <tr>
            <td class="label">Last SLA Status</td>
            <td class="value" id="lastSlaStatus">-</td>
        </tr>

        <tr>
            <td class="label">Total Requests Evaluated</td>
            <td class="value" id="slaTotalRequests">0</td>
        </tr>

        <tr>
            <td class="label">SLA Met</td>
            <td class="value sla-met" id="slaMet">0</td>
        </tr>

        <tr>
            <td class="label">SLA Violated</td>
            <td class="value sla-violated" id="slaViolated">0</td>
        </tr>

        <tr>
            <td class="label">SLA Compliance</td>
            <td class="value" id="slaCompliance">0 %</td>
        </tr>

        <tr>
            <td class="label">Average Latency</td>
            <td class="value" id="slaAverageLatency">0 ms</td>
        </tr>

    </table>

    </section>

    <section class="tab-panel" id="memoryPanel" role="tabpanel" aria-labelledby="memoryTab" tabindex="0" hidden>

    <!-- ================================================= -->
    <!-- AGENT MEMORY -->
    <!-- ================================================= -->

    <h2>🧠 Agent Memory</h2>

    <table class="memory-table memory-summary">

        <tr>
            <td class="label">Total Experiences Stored</td>
            <td class="value memory-highlight" id="memorySize">0</td>
        </tr>

    </table>


    <table class="memory-table">

        <tr>

            <th>Server</th>
            <th>Experiences</th>
            <th>SLA Met</th>
            <th>SLA Violated</th>
            <th>Compliance</th>
            <th>Average Latency</th>

        </tr>


        <tr>

            <td class="server">Server 1</td>

            <td id="memoryRequests1">0</td>

            <td id="memoryMet1">0</td>

            <td id="memoryViolated1">0</td>

            <td id="memoryCompliance1">0 %</td>

            <td id="memoryLatency1">0 ms</td>

        </tr>


        <tr>

            <td class="server">Server 2</td>

            <td id="memoryRequests2">0</td>

            <td id="memoryMet2">0</td>

            <td id="memoryViolated2">0</td>

            <td id="memoryCompliance2">0 %</td>

            <td id="memoryLatency2">0 ms</td>

        </tr>


        <tr>

            <td class="server">Server 3</td>

            <td id="memoryRequests3">0</td>

            <td id="memoryMet3">0</td>

            <td id="memoryViolated3">0</td>

            <td id="memoryCompliance3">0 %</td>

            <td id="memoryLatency3">0 ms</td>

        </tr>
    </table>
    </section>


    <section class="tab-panel" id="failuresPanel" role="tabpanel" aria-labelledby="failuresTab" tabindex="0" hidden>
    <h2>🛡️ Failure Monitor</h2>
    <p class="overview-intro">A server with 3 failures in a row is marked UNHEALTHY, then RECOVERING after the cooldown. A server that is not listed below has had no failures.</p>
    <table class="memory-table memory-summary">
        <tr>
            <td class="label">Failures in a row before UNHEALTHY</td>
            <td class="value" id="failureThreshold">-</td>
        </tr>
        <tr>
            <td class="label">Cooldown before RECOVERING</td>
            <td class="value" id="failureCooldown">-</td>
        </tr>
        <tr>
            <td class="label">Failed requests (counted as SLA violations)</td>
            <td class="value" id="failureFailedRequests">0</td>
        </tr>
    </table>

    <h2>Server health states</h2>
    <table class="memory-table">
        <thead>
            <tr><th>Server</th><th>State</th><th>Details</th></tr>
        </thead>
        <tbody id="failureServersBody">
            <tr><td colspan="3" class="label">No failures recorded.</td></tr>
        </tbody>
    </table>

    <h2>Recent events</h2>
    <table class="memory-table">
        <thead>
            <tr><th>Time</th><th>Server</th><th>Event</th><th>Details</th></tr>
        </thead>
        <tbody id="failureEventsBody">
            <tr><td colspan="4" class="label">No events yet.</td></tr>
        </tbody>
    </table>
    </section>

    <section class="tab-panel" id="backupsPanel" role="tabpanel" aria-labelledby="backupsTab" tabindex="0" hidden>
    <h2>💾 Database Backups</h2>
    <p class="overview-intro">Backups of the MySQL table agent_experiences, created by the mysql-backup CronJob every 5 minutes.</p>
    <table class="memory-table memory-summary">
        <tr>
            <td class="label">Backups stored</td>
            <td class="value" id="backupCount">-</td>
        </tr>
        <tr>
            <td class="label">Latest backup</td>
            <td class="value" id="backupLatest">-</td>
        </tr>
    </table>
    <p class="overview-intro" id="backupNote"></p>
    <table class="memory-table">
        <thead>
            <tr><th>Backup</th><th>Created</th><th>Rows</th><th>Size</th><th>Checksum</th></tr>
        </thead>
        <tbody id="backupsBody">
            <tr><td colspan="5" class="label">Loading...</td></tr>
        </tbody>
    </table>
    </section>

    <section class="tab-panel" id="resultsPanel" role="tabpanel" aria-labelledby="resultsTab" tabindex="0" hidden>
    <h2>📊 Experiment Results</h2>
    <p class="overview-intro">Agentic AI router compared with round-robin in three scenarios: all servers healthy, Server 3 down, and Server 3 slow (+600 ms). Generated by run_experiment.py.</p>
    <div class="result-grid">
        <div class="result-card">
            <img data-result="1_sla_compliance.png" alt="SLA compliance graph" onerror="this.closest('.result-card').classList.add('missing')">
            <p class="missing-note">Graph not found. Run run_experiment.py and redeploy.</p>
            <p>SLA compliance: share of requests answered within 500 ms. Higher is better.</p>
        </div>
        <div class="result-card">
            <img data-result="2_p95_latency.png" alt="p95 latency graph" onerror="this.closest('.result-card').classList.add('missing')">
            <p class="missing-note">Graph not found. Run run_experiment.py and redeploy.</p>
            <p>p95 latency: 95% of requests were faster than this. Lower is better. The red line is the 500 ms SLA.</p>
        </div>
        <div class="result-card">
            <img data-result="3_failed_requests.png" alt="Failed requests graph" onerror="this.closest('.result-card').classList.add('missing')">
            <p class="missing-note">Graph not found. Run run_experiment.py and redeploy.</p>
            <p>Failed requests: share of requests that got no answer. Lower is better.</p>
        </div>
        <div class="result-card">
            <img data-result="4_requests_per_server_slow.png" alt="Requests per server graph" onerror="this.closest('.result-card').classList.add('missing')">
            <p class="missing-note">Graph not found. Run run_experiment.py and redeploy.</p>
            <p>Where the requests went while Server 3 was slow. Shows how much traffic the router moved away from it.</p>
        </div>
    </div>
    </section>

    <div class="footer">
        Dynamic Cloud Load Balancer | Agentic AI Traffic Routing
    </div>


</div>


<script>


    // ========================================================
    // UPDATE DASHBOARD
    // ========================================================

    function getRoutingSuitability(score) {
        const value = Number(score);
        if (!Number.isFinite(value)) return { label: "Unknown", className: "" };
        if (value < 0.50) return { label: "Low suitability", className: "suitability-low" };
        if (value < 0.75) return { label: "Moderate suitability", className: "suitability-moderate" };
        return { label: "High suitability", className: "suitability-high" };
    }

    async function updateDashboard() {

        try {

            const response = await fetch("/metrics");

            const data = await response.json();

            try { updateFailures(data); } catch (failureError) { console.log("Failures tab error:", failureError); }


            // =================================================
            // TRAFFIC COLLECTOR
            // =================================================

            document.getElementById("totalRequests").innerText =
                data.total_requests;
            document.getElementById("overviewTotalRequests").innerText =
                data.total_requests ?? 0;

            document.getElementById("active").innerText =
                data.active_requests;
            document.getElementById("overviewActiveRequests").innerText =
                data.active_requests ?? 0;

            document.getElementById("rate").innerText =
                data.request_rate.toFixed(2) + " req/s";
            document.getElementById("overviewRequestRate").innerText =
                Number(data.request_rate ?? 0).toFixed(2) + " req/s";


            // =================================================
            // LAST REQUEST
            // =================================================

            if (data.last_request) {

                document.getElementById("requestId").innerText =
                    data.last_request.request_id;

                document.getElementById("method").innerText =
                    data.last_request.method;

                document.getElementById("endpoint").innerText =
                    data.last_request.endpoint;

                document.getElementById("payload").innerText =
                    data.last_request.payload_size + " bytes";

            }


            // =================================================
            // TRAFFIC PROFILING AGENT
            // =================================================

            if (data.workload_type) {

                document.getElementById("workloadType").innerText =
                    data.workload_type;

            }


            if (data.traffic_state) {

                document.getElementById("trafficState").innerText =
                    data.traffic_state;

            }


            if (data.rate_variance !== undefined) {

                document.getElementById("rateVariance").innerText =
                    data.rate_variance;

            }


            // =================================================
            // DECISION / ROUTING AGENT
            // =================================================

            if (data.latest_decision) {

                const decision =
                    data.latest_decision;


                document.getElementById("selectedServer").innerText =
                    decision.selected_server || "-";
                document.getElementById("overviewSelectedServer").innerText =
                    decision.selected_server || "Waiting for traffic";


                document.getElementById("selectedScore").innerText =
                    decision.selected_score !== undefined
                        ? Number(decision.selected_score).toFixed(4)
                        : "-";


                document.getElementById("decisionStatus").innerText =
                    decision.decision || "-";


                if (decision.server_scores) {

                    decision.server_scores.forEach(result => {

                        const server =
                            result.server;


                        const scoreId = {

                            "Server 1": "decisionScore1",
                            "Server 2": "decisionScore2",
                            "Server 3": "decisionScore3"

                        }[server];


                        const statusId = {
                            "Server 1": "decisionStatus1",
                            "Server 2": "decisionStatus2",
                            "Server 3": "decisionStatus3"
                        }[server];
                        const suitabilityId = {
                            "Server 1": "decisionSuitability1",
                            "Server 2": "decisionSuitability2",
                            "Server 3": "decisionSuitability3"
                        }[server];

                        if (scoreId && statusId && suitabilityId) {
                            const score = Number(result.score);
                            document.getElementById(scoreId).innerText = Number.isFinite(score) ? score.toFixed(4) : "-";

                            const statusElement = document.getElementById(statusId);
                            statusElement.innerText = result.status || "-";
                            statusElement.className = result.status === "HEALTHY" ? "healthy" : "unhealthy";

                            const suitability = getRoutingSuitability(score);
                            const suitabilityElement = document.getElementById(suitabilityId);
                            suitabilityElement.innerText = suitability.label;
                            suitabilityElement.className = "suitability-badge " + suitability.className;
                        }

                    });

                }

            }


            // =================================================
            // SLA REFLECTION AGENT
            // =================================================

            if (data.latest_sla) {

                const sla =
                    data.latest_sla;


                document.getElementById("slaLimit").innerText =
                    (sla.sla_limit_ms !== undefined
                        ? sla.sla_limit_ms
                        : "-") + " ms";


                document.getElementById("lastActualLatency").innerText =
                    (sla.actual_latency_ms !== undefined
                        ? Number(sla.actual_latency_ms).toFixed(2)
                        : "-") + " ms";


                const slaStatus =
                    sla.status || "-";


                document.getElementById("lastSlaStatus").innerText =
                    slaStatus;


                document.getElementById("lastSlaStatus").className =
                    slaStatus === "SLA_MET"
                        ? "value sla-met"
                        : slaStatus === "SLA_VIOLATED"
                            ? "value sla-violated"
                            : "value";

            }


            if (data.sla_statistics) {

                const stats =
                    data.sla_statistics;


                document.getElementById("slaTotalRequests").innerText =
                    stats.total_requests ?? 0;


                document.getElementById("slaMet").innerText =
                    stats.sla_met ?? 0;


                document.getElementById("slaViolated").innerText =
                    stats.sla_violated ?? 0;


                document.getElementById("slaCompliance").innerText =
                    Number(
                        stats.compliance_percentage ?? 0
                    ).toFixed(2) + " %";


                document.getElementById("slaAverageLatency").innerText =
                    Number(
                        stats.average_latency_ms ?? 0
                    ).toFixed(2) + " ms";
                document.getElementById("overviewSlaCompliance").innerText =
                    Number(stats.compliance_percentage ?? 0).toFixed(2) + "%";
                document.getElementById("overviewAverageLatency").innerText =
                    Number(stats.average_latency_ms ?? 0).toFixed(2) + " ms";

            }


            // =================================================
            // AGENT MEMORY
            // =================================================

            document.getElementById("memorySize").innerText =
                data.memory_size ?? 0;


            if (data.memory_server_statistics) {

                const memoryStats =
                    data.memory_server_statistics;


                const serverIds = {

                    "Server 1": "1",
                    "Server 2": "2",
                    "Server 3": "3"

                };


                Object.keys(serverIds).forEach(server => {

                    const stats =
                        memoryStats[server];


                    if (!stats) {
                        return;
                    }


                    const id =
                        serverIds[server];


                    document.getElementById(
                        "memoryRequests" + id
                    ).innerText =
                        stats.total_requests ?? 0;


                    document.getElementById(
                        "memoryMet" + id
                    ).innerText =
                        stats.sla_met ?? 0;


                    document.getElementById(
                        "memoryViolated" + id
                    ).innerText =
                        stats.sla_violated ?? 0;


                    document.getElementById(
                        "memoryCompliance" + id
                    ).innerText =
                        Number(
                            stats.compliance_percentage ?? 0
                        ).toFixed(2) + " %";


                    document.getElementById(
                        "memoryLatency" + id
                    ).innerText =
                        Number(
                            stats.average_latency_ms ?? 0
                        ).toFixed(2) + " ms";

                });

            }


            // =================================================
            // RESOURCE MONITORING AGENT
            // =================================================

            if (data.resource_metrics) {


                // ---------------------------------------------
                // SERVER 1
                // ---------------------------------------------

                if (data.resource_metrics["Server 1"]) {

                    const r1 =
                        data.resource_metrics["Server 1"];


                    document.getElementById("cpu1").innerText =
                        r1.cpu_percent.toFixed(2) + " %";


                    document.getElementById("memory1").innerText =
                        r1.memory_percent.toFixed(2) + " %";


                    document.getElementById("memoryUsage1").innerText =
                        r1.memory_usage_mb.toFixed(2) + " MB";


                    document.getElementById("active1").innerText =
                        r1.active_connections;


                    document.getElementById("latency1").innerText =
                        r1.latency_ms + " ms";


                    document.getElementById("health1").innerText =
                        serverHealthText(r1);


                    document.getElementById("health1").className =
                        serverHealthClass(r1);


                    document.getElementById("restart1").innerText =
                        r1.restart_count;

                }


                // ---------------------------------------------
                // SERVER 2
                // ---------------------------------------------

                if (data.resource_metrics["Server 2"]) {

                    const r2 =
                        data.resource_metrics["Server 2"];


                    document.getElementById("cpu2").innerText =
                        r2.cpu_percent.toFixed(2) + " %";


                    document.getElementById("memory2").innerText =
                        r2.memory_percent.toFixed(2) + " %";


                    document.getElementById("memoryUsage2").innerText =
                        r2.memory_usage_mb.toFixed(2) + " MB";


                    document.getElementById("active2").innerText =
                        r2.active_connections;


                    document.getElementById("latency2").innerText =
                        r2.latency_ms + " ms";


                    document.getElementById("health2").innerText =
                        serverHealthText(r2);


                    document.getElementById("health2").className =
                        serverHealthClass(r2);


                    document.getElementById("restart2").innerText =
                        r2.restart_count;

                }


                // ---------------------------------------------
                // SERVER 3
                // ---------------------------------------------

                if (data.resource_metrics["Server 3"]) {

                    const r3 =
                        data.resource_metrics["Server 3"];


                    document.getElementById("cpu3").innerText =
                        r3.cpu_percent.toFixed(2) + " %";


                    document.getElementById("memory3").innerText =
                        r3.memory_percent.toFixed(2) + " %";


                    document.getElementById("memoryUsage3").innerText =
                        r3.memory_usage_mb.toFixed(2) + " MB";


                    document.getElementById("active3").innerText =
                        r3.active_connections;


                    document.getElementById("latency3").innerText =
                        r3.latency_ms + " ms";


                    document.getElementById("health3").innerText =
                        serverHealthText(r3);


                    document.getElementById("health3").className =
                        serverHealthClass(r3);


                    document.getElementById("restart3").innerText =
                        r3.restart_count;

                }

            }

        }

        catch (error) {

            console.log(
                "Dashboard metrics error:",
                error
            );

        }

    }


    // ========================================================
    // REFRESH DASHBOARD EVERY SECOND
    // ========================================================

    setInterval(
        updateDashboard,
        1000
    );


    // Initial update

    updateDashboard();

    // ========================================================
    // FAILURES TAB (data comes from /metrics -> failure_monitor)
    // ========================================================

    function makeCell(text, className) {
        const td = document.createElement("td");
        td.textContent = text;
        if (className) td.className = className;
        return td;
    }

    function failureStateClass(state) {
        const s = String(state).toUpperCase();
        if (s === "HEALTHY") return "healthy";
        if (s === "UNHEALTHY") return "unhealthy";
        return "state-recovering";
    }

    function describeFields(obj, skipKeys) {
        return Object.entries(obj)
            .filter(([k, v]) => !skipKeys.includes(k) && v !== null && typeof v !== "object")
            .map(([k, v]) => k.replace(/_/g, " ") + ": " + v)
            .join("  |  ");
    }

    function formatEventTime(value) {
        if (typeof value === "number") {
            const ms = value < 1e12 ? value * 1000 : value;
            return new Date(ms).toLocaleTimeString();
        }
        return value ? String(value) : "-";
    }

    function fillEmptyRow(body, columns, text) {
        body.innerHTML = "";
        const tr = document.createElement("tr");
        const td = makeCell(text, "label");
        td.colSpan = columns;
        tr.appendChild(td);
        body.appendChild(tr);
    }

    function updateFailures(data) {
        const monitor = data.failure_monitor || {};

        document.getElementById("failureThreshold").innerText =
            monitor.failure_threshold ?? "-";
        document.getElementById("failureCooldown").innerText =
            monitor.cooldown_seconds !== undefined ? monitor.cooldown_seconds + " s" : "-";
        document.getElementById("failureFailedRequests").innerText =
            (data.sla_statistics && data.sla_statistics.failed_requests) ?? 0;

        // ----- server states -----
        const serversBody = document.getElementById("failureServersBody");
        const servers = Object.entries(monitor.servers || {});
        if (servers.length === 0) {
            fillEmptyRow(serversBody, 3, "No failures recorded.");
        } else {
            serversBody.innerHTML = "";
            servers.forEach(([name, info]) => {
                const tr = document.createElement("tr");
                const details = (info && typeof info === "object") ? info : { state: info };
                const state = details.state || details.status || details.health_state || "-";
                tr.appendChild(makeCell(name, "server"));
                tr.appendChild(makeCell(state, failureStateClass(state)));
                tr.appendChild(makeCell(describeFields(details, ["state", "status", "health_state"]) || "-"));
                serversBody.appendChild(tr);
            });
        }

        // ----- recent events (newest first) -----
        const eventsBody = document.getElementById("failureEventsBody");
        const events = (monitor.recent_events || []).slice().reverse();
        if (events.length === 0) {
            fillEmptyRow(eventsBody, 4, "No events yet.");
        } else {
            eventsBody.innerHTML = "";
            events.forEach(ev => {
                const tr = document.createElement("tr");
                if (typeof ev !== "object" || ev === null) {
                    tr.appendChild(makeCell("-"));
                    tr.appendChild(makeCell("-"));
                    tr.appendChild(makeCell("-"));
                    tr.appendChild(makeCell(String(ev)));
                } else {
                    const eventName = ev.event || ev.type || ev.status || ev.state || "-";
                    tr.appendChild(makeCell(formatEventTime(ev.time ?? ev.timestamp ?? ev.at)));
                    tr.appendChild(makeCell(ev.server || "-", "server"));
                    tr.appendChild(makeCell(eventName, failureStateClass(eventName === "RECOVERED" ? "HEALTHY" : eventName)));
                    tr.appendChild(makeCell(
                        ev.message || ev.detail || ev.details ||
                        describeFields(ev, ["time", "timestamp", "at", "server", "event", "type", "status", "state"]) || "-"
                    ));
                }
                eventsBody.appendChild(tr);
            });
        }
    }

    // ========================================================
    // BACKUPS TAB (data comes from /admin/backups)
    // ========================================================

    // Servers tab: follow the Failure Monitor as well as Kubernetes readiness.
    function serverHealthText(r) {
        if (r.health_status === "RECOVERING") return "Recovering ⏳";
        if (r.health_status === "UNHEALTHY") return "Unhealthy ❌";
        return r.health === 1 ? "Ready ✅" : "Unhealthy ❌";
    }

    function serverHealthClass(r) {
        return r.health === 1 ? "healthy" : "unhealthy";
    }

    function formatBytes(value) {
        const n = Number(value);
        if (!Number.isFinite(n)) return "-";
        if (n < 1024) return n + " B";
        if (n < 1048576) return (n / 1024).toFixed(1) + " KB";
        return (n / 1048576).toFixed(2) + " MB";
    }

    async function loadBackups() {
        const body = document.getElementById("backupsBody");
        const note = document.getElementById("backupNote");
        try {
            const response = await fetch("/admin/backups");
            if (!response.ok) throw new Error("HTTP " + response.status);
            const info = await response.json();
            const list = Array.isArray(info) ? info : (info.backups || []);

            document.getElementById("backupCount").innerText = info.count ?? list.length;
            note.innerText = "";

            if (list.length === 0) {
                document.getElementById("backupLatest").innerText = "-";
                fillEmptyRow(body, 5, "No backups found yet.");
                return;
            }

            const first = list[0];
            document.getElementById("backupLatest").innerText =
                first.created_at || first.created || first.timestamp || first.name || "-";

            body.innerHTML = "";
            list.slice(0, 15).forEach(item => {
                const tr = document.createElement("tr");
                const checksum = item.checksum || item.sha256 || "";
                tr.appendChild(makeCell(item.name || item.file || item.filename || "-", "server"));
                tr.appendChild(makeCell(item.created_at || item.created || item.timestamp || "-"));
                tr.appendChild(makeCell(item.rows ?? item.row_count ?? "-"));
                tr.appendChild(makeCell(formatBytes(item.size_bytes ?? item.size)));
                tr.appendChild(makeCell(checksum ? String(checksum).slice(0, 12) + "..." : "-"));
                body.appendChild(tr);
            });
        } catch (error) {
            document.getElementById("backupCount").innerText = "-";
            document.getElementById("backupLatest").innerText = "-";
            note.innerText = "Backup list is not available yet (" + error.message + ").";
            fillEmptyRow(body, 5, "No data.");
        }
    }

    // ========================================================
    // RESULTS TAB (graph files come from /results/<name>)
    // ========================================================

    function loadResults() {
        document.querySelectorAll("img[data-result]").forEach(img => {
            img.closest(".result-card").classList.remove("missing");
            img.src = "/results/" + img.dataset.result + "?t=" + Date.now();
        });
    }

    // Backups change every 5 minutes, so refresh them slowly and only when visible.
    setInterval(() => {
        if (!document.getElementById("backupsPanel").hidden) loadBackups();
    }, 10000);

    const dashboardTabs = Array.from(
        document.querySelectorAll('[role="tab"]')
    );

    function activateDashboardTab(tab, moveFocus = false) {
        dashboardTabs.forEach(currentTab => {
            const isSelected = currentTab === tab;
            currentTab.setAttribute("aria-selected", String(isSelected));
            currentTab.tabIndex = isSelected ? 0 : -1;
            document.getElementById(
                currentTab.getAttribute("aria-controls")
            ).hidden = !isSelected;
        });

        if (tab.id === "backupsTab") { loadBackups(); }
        if (tab.id === "resultsTab") { loadResults(); }
        if (moveFocus) {
            tab.focus();
        }
    }

    dashboardTabs.forEach((tab, index) => {
        tab.addEventListener("click", () => activateDashboardTab(tab));
        tab.addEventListener("keydown", event => {
            let nextIndex;

            if (event.key === "ArrowRight") {
                nextIndex = (index + 1) % dashboardTabs.length;
            } else if (event.key === "ArrowLeft") {
                nextIndex = (index - 1 + dashboardTabs.length) % dashboardTabs.length;
            } else if (event.key === "Home") {
                nextIndex = 0;
            } else if (event.key === "End") {
                nextIndex = dashboardTabs.length - 1;
            } else {
                return;
            }

            event.preventDefault();
            activateDashboardTab(dashboardTabs[nextIndex], true);
        });
    });

    const themeToggle = document.getElementById("themeToggle");

    function setDashboardTheme(theme) {
        const isWhite = theme === "white";
        document.body.classList.toggle("white-theme", isWhite);
        document.body.classList.toggle("dark-theme", !isWhite);
        themeToggle.setAttribute("aria-pressed", String(isWhite));
        themeToggle.innerText = isWhite ? "🌙 Switch to dark mode" : "☀️ Switch to light mode";
    }

    themeToggle.addEventListener("click", () => {
        const isCurrentlyWhite = document.body.classList.contains("white-theme");
        setDashboardTheme(isCurrentlyWhite ? "dark" : "white");
    });


</script>


</body>

</html>
"""


def get_dashboard_html():
    """Return the dashboard HTML page."""
    return DASHBOARD_HTML