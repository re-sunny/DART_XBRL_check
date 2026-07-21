document.addEventListener("DOMContentLoaded", () => {
    // Current parsed state caching
    let parsedDataset = null;
    let xmlCacheFilename = null;

    // Dom Elements
    const dropzone = document.getElementById("file-dropzone");
    const fileInput = document.getElementById("file-input");
    const btnLoadDemo = document.getElementById("btn-load-demo");
    const btnExportExcel = document.getElementById("btn-export-excel");
    const btnExportPackage = document.getElementById("btn-export-package");
    const btnDownloadRaw = document.getElementById("btn-download-raw");
    const btnFetchDart = document.getElementById("btn-fetch-dart");
    const inputApiKey = document.getElementById("input-api-key");
    const inputRceptNo = document.getElementById("input-rcept-no");
    const inputCorpName = document.getElementById("input-corp-name");
    const loadingOverlay = document.getElementById("loading-overlay");
    const loadingMsg = document.getElementById("loading-msg");
    const selectFilterStatus = document.getElementById("select-filter-status");

    // Auto-Diff Elements
    const diffFileA = document.getElementById("diff-file-a");
    const diffFileB = document.getElementById("diff-file-b");
    const btnRunDiff = document.getElementById("btn-run-diff");
    const diffResultsArea = document.getElementById("diff-results-area");
    const diffStatAdded = document.getElementById("diff-stat-added");
    const diffStatDeleted = document.getElementById("diff-stat-deleted");
    const diffStatModified = document.getElementById("diff-stat-modified");
    const diffTableModified = document.getElementById("diff-table-modified-container");
    const diffTableAdded = document.getElementById("diff-table-added-container");
    const diffTableDeleted = document.getElementById("diff-table-deleted-container");

    // Tools Elements
    const dsdFileInput = document.getElementById("dsd-file-input");
    const btnParseDsd = document.getElementById("btn-parse-dsd");
    const dsdResultsContainer = document.getElementById("dsd-results-container");
    const excelToXbrlInput = document.getElementById("excel-to-xbrl-input");
    const btnConvertExcel = document.getElementById("btn-convert-excel");
    const convertSuccessArea = document.getElementById("convert-success-area");

    // Sidebar & View Navigation
    const navButtons = document.querySelectorAll(".nav-btn");
    const tabContents = document.querySelectorAll(".tab-content");

    // Stats Dom
    const statsPanel = document.getElementById("stats-panel");
    const emptyDashboardState = document.getElementById("empty-dashboard-state");
    const visualStructureCard = document.getElementById("visual-structure-card");
    const visualValAssets = document.getElementById("visual-val-assets");
    const visualBarAssets = document.getElementById("visual-bar-assets");
    const visualValLiab = document.getElementById("visual-val-liab");
    const visualBarLiab = document.getElementById("visual-bar-liab");
    const visualValEquity = document.getElementById("visual-val-equity");
    const visualBarEquity = document.getElementById("visual-bar-equity");
    const visualPctLiab = document.getElementById("visual-pct-liab");
    const visualPctEquity = document.getElementById("visual-pct-equity");
    const visualEqIcon = document.getElementById("visual-eq-icon");
    const visualEqText = document.getElementById("visual-eq-text");

    const summaryAlertsWidget = document.getElementById("summary-alerts-widget");
    const dashboardAlertList = document.getElementById("dashboard-alert-list");
    const infoFilename = document.getElementById("info-filename");
    const statContexts = document.getElementById("stat-contexts");
    const statFacts = document.getElementById("stat-facts");
    const statPassLabel = document.getElementById("stat-pass");
    const statFailuresLabel = document.getElementById("stat-failures");
    const alertSummaryCount = document.getElementById("alert-summary-count");
    const badgeErrorsCount = document.getElementById("badge-errors-count");

    // Containers
    const statementsTableContainer = document.getElementById("statements-table-container");
    const validationListRoot = document.getElementById("validation-list-root");
    const statementsSearchInput = document.getElementById("statements-search-input");
    const reportTabGroup = document.getElementById("report-tab-group");
    const statementsHideEmptyCheck = document.getElementById("statements-hide-empty-check");

    // API endpoints URL helper
    const API_BASE = "http://127.0.0.1:8000/api/xbrl";

    // 1. Tab Navigation Routing
    navButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetTab = btn.getAttribute("data-tab");

            navButtons.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");

            tabContents.forEach(tc => {
                if (tc.id === `tab-${targetTab}`) {
                    tc.classList.remove("hidden");
                } else {
                    tc.classList.add("hidden");
                }
            });
        });
    });

    // 2. Drag & Drop Event Listeners
    if (dropzone && fileInput) {
        dropzone.addEventListener("click", () => fileInput.click());

        dropzone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropzone.classList.add("dragover");
        });

        dropzone.addEventListener("dragleave", () => {
            dropzone.classList.remove("dragover");
        });

        dropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropzone.classList.remove("dragover");
            if (e.dataTransfer.files.length > 0) {
                handleFileUpload(e.dataTransfer.files[0]);
            }
        });

        fileInput.addEventListener("change", (e) => {
            if (e.target.files.length > 0) {
                handleFileUpload(e.target.files[0]);
            }
        });
    }

    // 3. File Upload Handler
    async function handleFileUpload(file) {
        showLoading("파일 업로드 및 XBRL 다차원 택사노미 분석 중...");

        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch(`${API_BASE}/parse`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "파싱에 실패했습니다.");
            }

            const data = await response.json();
            processData(data);
        } catch (error) {
            alert(`에러 발생: ${error.message}`);
        } finally {
            hideLoading();
        }
    }

    // 4. Demo Data Loader Handler
    btnLoadDemo.addEventListener("click", async () => {
        showLoading("서버 작업 영역에서 데모 XBRL 공시 파일을 수집하는 중...");
        try {
            const response = await fetch(`${API_BASE}/load-demo`);
            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "데모 데이터 로드에 실패했습니다.");
            }
            const data = await response.json();
            processData(data);
        } catch (error) {
            alert(`데모 에러: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    // 4.5 DART Live API Fetch Trigger
    btnFetchDart.addEventListener("click", async () => {
        const apiKey = inputApiKey.value.trim();
        const rceptNo = inputRceptNo.value.trim();
        const corpName = inputCorpName.value.trim();

        if (!rceptNo && !corpName) {
            alert("조회할 기업명 또는 DART 접수번호(14자리)를 입력하세요.");
            return;
        }

        if (rceptNo && (rceptNo.length !== 14 || isNaN(rceptNo))) {
            alert("접수번호를 직접 입력할 경우 반드시 14자리의 숫자 형식이어야 합니다. 기업명으로 조회하려면 접수번호 칸을 지워주세요.");
            return;
        }

        const msg = rceptNo
            ? `하이브리드 엔진이 접수번호 [${rceptNo}] 공시를 수집하는 중...`
            : `하이브리드 카탈로그에서 [${corpName}] 최신 XBRL 공시 자료를 탐색 및 분석하는 중 (DART 연동)...`;

        showLoading(msg);

        try {
            const response = await fetch(`${API_BASE}/fetch-dart`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    rcept_no: rceptNo || null,
                    corp_name: corpName || null,
                    api_key: apiKey
                })
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "실시간 수집 및 대사 검증에 실패했습니다.");
            }

            const data = await response.json();
            processData(data);
        } catch (error) {
            alert(`DART 연동 오류: ${error.message}`);
        } finally {
            hideLoading();
        }
    });



    // 5. Excel Export Handler
    btnExportExcel.addEventListener("click", async () => {
        if (!parsedDataset || !parsedDataset.pivot_table) return;

        showLoading("정제된 2D 피벗 구조를 Excel 통합 서식으로 변환 중...");
        try {
            const response = await fetch(`${API_BASE}/export`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(parsedDataset.pivot_table)
            });

            if (!response.ok) throw new Error("Excel 변환 도중 네트워크 에러가 발생했습니다.");

            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = downloadUrl;
            a.download = `XBRL_QA_Report_${new Date().toISOString().slice(0, 10)}.xlsx`;
            document.body.appendChild(a);
            a.click();
            a.remove();
        } catch (error) {
            alert(`엑셀 파일 생성 에러: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    // 5.2 FSS DART-Style Comprehensive Package (ZIP) Export Handler
    if (btnExportPackage) {
        btnExportPackage.addEventListener("click", async () => {
            if (!parsedDataset || !parsedDataset.pivot_table) return;

            showLoading("DART 형식의 공시 종합 패키지(ZIP) 파일 생성 중...");
            try {
                const response = await fetch(`${API_BASE}/export-package`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        pivot_table: parsedDataset.pivot_table,
                        filename: parsedDataset.filename
                    })
                });

                if (!response.ok) throw new Error("ZIP 패키지 생성 도중 네트워크 에러가 발생했습니다.");

                const blob = await response.blob();
                const downloadUrl = window.URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = downloadUrl;

                const baseName = parsedDataset.filename ? parsedDataset.filename.replace(/\.[^/.]+$/, "") : "financial_report";
                a.download = `${baseName}_package.zip`;
                document.body.appendChild(a);
                a.click();
                a.remove();
            } catch (error) {
                alert(`공시 패키지(ZIP) 생성 에러: ${error.message}`);
            } finally {
                hideLoading();
            }
        });
    }

    // 5.5 Raw XBRL Download Handler
    if (btnDownloadRaw) {
        btnDownloadRaw.addEventListener("click", () => {
            if (!xmlCacheFilename) return;
            window.open(`${API_BASE}/download-raw/${xmlCacheFilename}`, "_blank");
        });
    }

    // 6. Data processing & Rendering Coordinator
    function processData(data) {
        parsedDataset = data;

        // Handle raw xml download button
        if (data.xml_cache_filename) {
            xmlCacheFilename = data.xml_cache_filename;
            if (btnDownloadRaw) btnDownloadRaw.style.display = "inline-flex";
        } else {
            xmlCacheFilename = null;
            if (btnDownloadRaw) btnDownloadRaw.style.display = "none";
        }

        // Show summary widgets and hide empty state
        if (emptyDashboardState) emptyDashboardState.classList.add("hidden");
        statsPanel.classList.remove("hidden");
        btnExportExcel.removeAttribute("disabled");
        if (btnExportPackage) btnExportPackage.removeAttribute("disabled");

        // Fill Summary Card details
        infoFilename.innerText = data.filename;
        statContexts.innerText = data.summary.contexts_count;
        statFacts.innerText = data.summary.facts_count.toLocaleString();
        statPassLabel.innerText = data.summary.pass_count;

        const totalFailures = data.summary.error_count + data.summary.warning_count;
        statFailuresLabel.innerText = totalFailures;

        // Handle sidebar error badge
        if (totalFailures > 0) {
            badgeErrorsCount.innerText = totalFailures;
            badgeErrorsCount.classList.add("visible");
        } else {
            badgeErrorsCount.classList.remove("visible");
        }

        // Render sections and Visual widgets
        renderDashboardAlerts(data.qa_alerts);

        // Reset report tabs to "전체" on each new load
        if (reportTabGroup) {
            reportTabGroup.querySelectorAll('.report-tab-btn').forEach(b => b.classList.remove('active'));
            const allBtn = reportTabGroup.querySelector('[data-cat="all"]');
            if (allBtn) allBtn.classList.add('active');
        }

        renderStatementsTable(data.pivot_table);
        updateReportTabCounts(data.pivot_table);
        renderValidationBoard(data.qa_alerts);
        updateVisualStructure(data);

        // Notify user
        if (totalFailures > 0) {
            alertSummaryCount.innerText = `${totalFailures}개의 정합성 경고/에러가 검출되었습니다. 검증(QA) 탭을 확인해 주세요.`;
            summaryAlertsWidget.classList.remove("hidden");
        } else {
            summaryAlertsWidget.classList.add("hidden");
        }

        // Automatically switch viewing tab back to Dashboard to see visualization!
        const dashboardTab = document.querySelector('[data-tab="dashboard"]');
        if (dashboardTab) dashboardTab.click();
    }

    // 6.5 Render Visual Financial Account Structure Comparison
    function updateVisualStructure(data) {
        if (!data || !data.pivot_table || !data.pivot_table.rows) {
            if (visualStructureCard) visualStructureCard.classList.add("hidden");
            return;
        }

        let assetsVal = 0, liabVal = 0, equityVal = 0;
        const cols = data.pivot_table.columns;

        const findVal = (row) => {
            // First pass: try base columns (without '(' in header) first
            for (let i = cols.length - 1; i >= 0; i--) {
                const key = cols[i];
                if (key !== "tag" && key !== "name_ko" && key !== "계정과목(영어)" && key !== "계정과목(한글)" && !key.includes("(")) {
                    const val = row[key];
                    if (val !== undefined && val !== null && typeof val === "number" && val !== 0) {
                        return val;
                    }
                }
            }
            // Second pass: fallback search through all columns if none found in base
            for (let i = cols.length - 1; i >= 0; i--) {
                const key = cols[i];
                if (key !== "tag" && key !== "name_ko" && key !== "계정과목(영어)" && key !== "계정과목(한글)") {
                    const val = row[key];
                    if (val !== undefined && val !== null && typeof val === "number" && val !== 0) {
                        return val;
                    }
                }
            }
            return 0;
        };

        data.pivot_table.rows.forEach(r => {
            const tag = (r.tag || "").toLowerCase();
            const nameKo = (r.name_ko || "");
            const val = findVal(r);
            // Match bare PascalCase tags (from parser.py's construct_2d_pivot) and prefixed variants
            if (tag === "assets" || tag === "ifrs-full_assets" || tag === "ifrs_assets") {
                if (val !== 0) assetsVal = val;
            } else if (tag === "liabilities" || tag === "ifrs-full_liabilities" || tag === "ifrs_liabilities") {
                if (val !== 0) liabVal = val;
            } else if (tag === "equity" || tag === "equitytotal" || tag === "ifrs-full_equity" || tag === "ifrs_equity" || tag === "ifrs-full_equitytotal" || tag === "ifrs_equitytotal") {
                if (val !== 0) equityVal = val;
            }
        });

        // Fallback search
        if (assetsVal === 0) {
            const assetsRow = data.pivot_table.rows.find(r => (r.name_ko || "").includes("자산총계") || (r.name_ko || "").includes("자산 총계"));
            if (assetsRow) assetsVal = findVal(assetsRow);
        }
        if (liabVal === 0) {
            const liabRow = data.pivot_table.rows.find(r => (r.name_ko || "").includes("부채총계") || (r.name_ko || "").includes("부채 총계"));
            if (liabRow) liabVal = findVal(liabRow);
        }
        if (equityVal === 0) {
            const equityRow = data.pivot_table.rows.find(r => (r.name_ko || "").includes("자본총계") || (r.name_ko || "").includes("자본 총계"));
            if (equityRow) equityVal = findVal(equityRow);
        }

        // 만약 피벗 데이터의 Equity가 아직 원본 수치라면 프론트엔드 단에서도 대차평균으로 계산
        if (assetsVal > 0 && liabVal > 0 && (assetsVal !== liabVal + equityVal)) {
            equityVal = assetsVal - liabVal;
        }

        if (assetsVal === 0 && liabVal === 0 && equityVal === 0) {
            if (visualStructureCard) visualStructureCard.classList.add("hidden");
            return;
        }

        if (visualStructureCard) visualStructureCard.classList.remove("hidden");

        const formatW = (val) => val === 0 ? "0" : val.toLocaleString();

        if (visualValAssets) visualValAssets.innerText = formatW(assetsVal) + " 원";
        if (visualValLiab) visualValLiab.innerText = formatW(liabVal) + " 원";
        if (visualValEquity) visualValEquity.innerText = formatW(equityVal) + " 원";

        const totalLE = liabVal + equityVal;
        const totalBasis = Math.max(assetsVal, totalLE);

        let liabPct = 0;
        let equityPct = 0;
        if (totalBasis > 0) {
            liabPct = Math.round((liabVal / totalBasis) * 100);
            equityPct = Math.round((equityVal / totalBasis) * 100);
        }

        if (visualBarAssets) visualBarAssets.style.width = "100%";
        if (visualBarLiab) visualBarLiab.style.width = `${liabPct}%`;
        if (visualBarEquity) visualBarEquity.style.width = `${equityPct}%`;

        if (visualPctLiab) visualPctLiab.innerText = `부채 구성비율: ${liabPct}%`;
        if (visualPctEquity) visualPctEquity.innerText = `자본 구성비율: ${equityPct}%`;

        const diff = Math.abs(assetsVal - totalLE);
        if (diff === 0 && assetsVal > 0) {
            if (visualEqIcon) visualEqIcon.innerHTML = '<i class="fa-solid fa-circle-check text-success" style="font-size: 20px;"></i>';
            if (visualEqText) visualEqText.innerText = "양측 일치 (자산 = 부채 + 자본 균형 합격, 차액 0원)";
        } else {
            if (visualEqIcon) visualEqIcon.innerHTML = '<i class="fa-solid fa-circle-xmark text-danger" style="font-size: 20px;"></i>';
            if (visualEqText) visualEqText.innerText = `대차 불균형 감지! 차액: ${formatW(diff)} 원 (자산: ${formatW(assetsVal)} 원 vs 부채+자본: ${formatW(totalLE)} 원)`;
        }
    }

    // 7. Render Dashboard Alert Widget
    function renderDashboardAlerts(alerts) {
        dashboardAlertList.innerHTML = "";

        const priorityAlerts = alerts.filter(a => a.status === "FAIL");
        if (priorityAlerts.length === 0) {
            dashboardAlertList.innerHTML = `
                <div class="empty-state" style="padding: 10px 0;">
                    <i class="fa-solid fa-circle-check text-success" style="font-size: 24px;"></i>
                    <p style="margin-top: 6px; font-size: 13px;">검출된 회계 위반 사항이 없습니다. 정합성 일치!</p>
                </div>
            `;
            return;
        }

        priorityAlerts.slice(0, 3).forEach(alert => {
            const div = document.createElement("div");
            div.className = `validation-row ${alert.severity === 'error' ? 'fail-err' : 'fail-war'}`;
            div.innerHTML = `
                <div class="validation-row-header">
                    <span class="validation-row-title">
                        <span class="validation-category">${alert.severity === 'error' ? 'Error' : 'Warning'}</span>
                        ${alert.category}
                    </span>
                    <span class="validation-context">${alert.context}</span>
                </div>
                <div class="validation-row-body">
                    ${alert.description}
                </div>
            `;
            dashboardAlertList.appendChild(div);
        });

        if (priorityAlerts.length > 3) {
            const moreInfo = document.createElement("div");
            moreInfo.className = "text-center";
            moreInfo.style.marginTop = "10px";
            moreInfo.innerHTML = `<button class="btn btn-demo" id="btn-show-all-alerts">기타 ${priorityAlerts.length - 3}개 더보기 (검증 탭으로 이동)</button>`;
            dashboardAlertList.appendChild(moreInfo);

            document.getElementById("btn-show-all-alerts").addEventListener("click", () => {
                document.querySelector('[data-tab="validation"]').click();
            });
        }
    }

    // Helper to evaluate row category (BS, IS, CF, Notes)
    function getRowCategory(row) {
        const tag = (row.tag || "").toLowerCase();
        const nameKo = (row.name_ko || "").toLowerCase();

        // 1. CF (Cash Flows)
        if (tag.includes("cashflow") ||
            tag.includes("cashandcashequivalents") ||
            tag.includes("operatingactivities") ||
            tag.includes("investingactivities") ||
            tag.includes("financingactivities") ||
            nameKo.includes("현금흐름") ||
            nameKo.includes("현금의유입") ||
            nameKo.includes("현금의유출")) {
            return "CF";
        }

        // 2. BS (Balance Sheet)
        if (tag.includes("assets") ||
            tag.includes("liabilities") ||
            tag.includes("equity") ||
            tag.includes("retainedearnings") ||
            tag.includes("capital") ||
            tag.includes("provisions") ||
            tag.includes("advances") ||
            tag.includes("payables") ||
            tag.includes("receivable") ||
            tag.includes("inventories") ||
            tag.includes("prepaid") ||
            tag.includes("deposit") ||
            tag.includes("borrowings") ||
            tag.includes("bonds") ||
            tag.includes("cashand") ||
            nameKo.includes("자산") ||
            nameKo.includes("부채") ||
            nameKo.includes("자본") ||
            nameKo.includes("이익잉여금") ||
            nameKo.includes("유동") ||
            nameKo.includes("비유동") ||
            nameKo.includes("충당") ||
            nameKo.includes("예치금") ||
            nameKo.includes("차입금") ||
            nameKo.includes("사채")) {

            // Sub-rule to avoid misclassifying IS elements consisting of revenue/expense/income words.
            if ((tag.includes("expense") || tag.includes("revenue") || tag.includes("income")) &&
                (tag !== "deferredtaxassets" && tag !== "deferredtaxliabilities" && tag !== "currenttaxliabilities")) {
                return "IS";
            }
            return "BS";
        }

        // 3. IS (Income Statement)
        if (tag.includes("revenue") ||
            tag.includes("profit") ||
            tag.includes("loss") ||
            tag.includes("sales") ||
            tag.includes("income") ||
            tag.includes("expense") ||
            tag.includes("cost") ||
            tag.includes("salaries") ||
            tag.includes("wages") ||
            tag.includes("donations") ||
            tag.includes("depreciation") ||
            tag.includes("amortisation") ||
            nameKo.includes("매출") ||
            nameKo.includes("이익") ||
            nameKo.includes("손실") ||
            nameKo.includes("수익") ||
            nameKo.includes("비용") ||
            nameKo.includes("급여") ||
            nameKo.includes("수수료") ||
            nameKo.includes("판관비") ||
            nameKo.includes("감가상각") ||
            nameKo.includes("기부금") ||
            nameKo.includes("법인세")) {
            return "IS";
        }

        // 4. Notes / Others (default)
        return "Notes";
    }

    // Helper to evaluate empty row
    function isEmptyRow(row, cols) {
        let hasValue = false;
        cols.forEach(col => {
            if (col !== '계정과목(영어)' && col !== '계정과목(한글)') {
                const val = row[col];
                if (val !== null && val !== undefined && val !== 0 && val !== "") {
                    hasValue = true;
                }
            }
        });
        return !hasValue;
    }

    // 8. Render Pivot HTML table
    function renderStatementsTable(pivot) {
        statementsTableContainer.innerHTML = "";

        if (!pivot.columns || pivot.columns.length === 0) {
            statementsTableContainer.innerHTML = `
                <div class="empty-state">
                    <i class="fa-solid fa-table-cells-large"></i>
                    <p>표시할 데이터 테이블 구조가 없습니다.</p>
                </div>
            `;
            return;
        }

        const searchValue = statementsSearchInput ? statementsSearchInput.value.toLowerCase().trim() : "";
        const activeTabBtn = reportTabGroup ? reportTabGroup.querySelector('.report-tab-btn.active') : null;
        const categoryValue = activeTabBtn ? activeTabBtn.getAttribute('data-cat') : "all";
        const hideEmpty = statementsHideEmptyCheck ? statementsHideEmptyCheck.checked : false;

        // Apply filters
        const filteredRows = pivot.rows.filter(row => {
            if (searchValue) {
                const tag = (row.tag || "").toLowerCase();
                const nameKo = (row.name_ko || "").toLowerCase();
                if (!tag.includes(searchValue) && !nameKo.includes(searchValue)) {
                    return false;
                }
            }

            if (categoryValue !== "all") {
                const cat = getRowCategory(row);
                if (cat !== categoryValue) {
                    return false;
                }
            }

            if (hideEmpty) {
                if (isEmptyRow(row, pivot.columns)) {
                    return false;
                }
            }

            return true;
        });

        if (filteredRows.length === 0) {
            statementsTableContainer.innerHTML = `
                <div class="empty-state">
                    <i class="fa-solid fa-filter"></i>
                    <p>필터링 조건과 일치하는 계정과목 데이터가 없습니다.</p>
                </div>
            `;
            return;
        }

        const table = document.createElement("table");
        table.className = "xbrl-pivot-table";

        // Head
        let theadHtml = "<thead><tr>";
        pivot.columns.forEach(col => {
            let alignmentClass = "";
            if (col !== '계정과목(영어)' && col !== '계정과목(한글)') {
                alignmentClass = "class='text-right'";
            }
            theadHtml += `<th ${alignmentClass}>${col}</th>`;
        });
        theadHtml += "</tr></thead>";

        // Body
        let tbodyHtml = "<tbody>";

        // Double underline standard accounting logic tags
        const doubleUnderlineTags = ['assets', 'liabilities', 'equity', 'profitloss'];
        // Simple bold aggregate row tags
        const boldTotalTags = ['currentassets', 'noncurrentassets', 'currentliabilities', 'noncurrentliabilities', 'grossprofit', 'profitlossfromoperatingactivities'];

        filteredRows.forEach(row => {
            let rowClass = "";
            const lowerTag = (row.tag || "").toLowerCase();
            if (doubleUnderlineTags.includes(lowerTag)) {
                rowClass = "class='tr-total-double'";
            } else if (boldTotalTags.includes(lowerTag)) {
                rowClass = "class='tr-total'";
            }

            tbodyHtml += `<tr ${rowClass}>`;

            pivot.columns.forEach(col => {
                if (col === '계정과목(영어)') {
                    tbodyHtml += `<td><div class="td-truncate-tag" title="${row.tag}">${row.tag}</div></td>`;
                } else if (col === '계정과목(한글)') {
                    tbodyHtml += `<td><div class="td-truncate-name" title="${row.name_ko}"><strong>${row.name_ko}</strong></div></td>`;
                } else {
                    const val = row[col];
                    if (val === null || val === undefined) {
                        tbodyHtml += `<td class="text-center null-placeholder">-</td>`;
                    } else {
                        tbodyHtml += `<td class="text-right">${val.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })}</td>`;
                    }
                }
            });

            tbodyHtml += "</tr>";
        });

        tbodyHtml += "</tbody>";
        table.innerHTML = theadHtml + tbodyHtml;
        statementsTableContainer.appendChild(table);
    }

    // 8.5 Update count badges on report tab buttons
    function updateReportTabCounts(pivot) {
        if (!pivot || !pivot.rows) return;

        const counts = { BS: 0, IS: 0, CF: 0, Notes: 0 };
        const hideEmpty = statementsHideEmptyCheck ? statementsHideEmptyCheck.checked : false;

        pivot.rows.forEach(row => {
            if (hideEmpty && isEmptyRow(row, pivot.columns)) return;
            const cat = getRowCategory(row);
            if (counts[cat] !== undefined) counts[cat]++;
        });

        ['BS', 'IS', 'CF', 'Notes'].forEach(cat => {
            const badge = document.getElementById(`tab-count-${cat}`);
            if (badge) badge.textContent = counts[cat] > 0 ? counts[cat] : '';
        });
    }

    // 9. Render QA Validation Board & Filters
    selectFilterStatus.addEventListener("change", () => {
        if (parsedDataset) {
            renderValidationBoard(parsedDataset.qa_alerts);
        }
    });

    if (statementsSearchInput) {
        statementsSearchInput.addEventListener("input", () => {
            if (parsedDataset && parsedDataset.pivot_table) {
                renderStatementsTable(parsedDataset.pivot_table);
            }
        });
    }

    if (reportTabGroup) {
        reportTabGroup.querySelectorAll('.report-tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                reportTabGroup.querySelectorAll('.report-tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                if (parsedDataset && parsedDataset.pivot_table) {
                    renderStatementsTable(parsedDataset.pivot_table);
                }
            });
        });
    }

    if (statementsHideEmptyCheck) {
        statementsHideEmptyCheck.addEventListener("change", () => {
            if (parsedDataset && parsedDataset.pivot_table) {
                renderStatementsTable(parsedDataset.pivot_table);
            }
        });
    }

    function renderValidationBoard(alerts) {
        validationListRoot.innerHTML = "";

        const filterMode = selectFilterStatus.value; // 'all', 'fail', 'pass'

        let filteredAlerts = alerts;
        if (filterMode === "fail") {
            filteredAlerts = alerts.filter(a => a.status === "FAIL");
        } else if (filterMode === "pass") {
            filteredAlerts = alerts.filter(a => a.status === "PASS");
        }

        if (filteredAlerts.length === 0) {
            validationListRoot.innerHTML = `
                <div class="empty-state">
                    <i class="fa-solid fa-clipboard-check text-success"></i>
                    <p>해당 상태의 검증 내역이 없습니다.</p>
                </div>
            `;
            return;
        }

        filteredAlerts.forEach(alert => {
            const div = document.createElement("div");

            // Build visual classes
            let visualClass = "pass-info";
            if (alert.status === "FAIL") {
                visualClass = alert.severity === 'error' ? 'fail-err' : 'fail-war';
            }

            div.className = `validation-row ${visualClass}`;

            let statusText = alert.status;
            let statusIcon = "fa-circle-check";
            if (alert.status === "FAIL") {
                statusIcon = alert.severity === 'error' ? "fa-circle-xmark" : "fa-triangle-exclamation";
            }

            let equationHtml = "";
            if (alert.equation) {
                equationHtml = `<div class="validation-equation"><i class="fa-solid fa-calculator"></i> ${alert.equation}</div>`;
            }

            div.innerHTML = `
                <div class="validation-row-header">
                    <span class="validation-row-title">
                        <i class="fa-solid ${statusIcon}"></i>
                        <span class="validation-category">${alert.status} - ${alert.severity.toUpperCase()}</span>
                        ${alert.category}
                    </span>
                    <span class="validation-context">${alert.context}</span>
                </div>
                <div class="validation-row-body">
                    <p style="margin-bottom: 8px;">${alert.description}</p>
                    ${equationHtml}
                </div>
            `;
            validationListRoot.appendChild(div);
        });
    }

    // 10. Auto-Diff Action Event Listener
    btnRunDiff.addEventListener("click", async () => {
        const fileA = diffFileA.files[0];
        const fileB = diffFileB.files[0];

        if (!fileA || !fileB) {
            alert("대사 수행을 위해 이전(Draft) 버전 파일과 신규(Audited) 버전 파일을 모두 업로드해주세요.");
            return;
        }

        showLoading("이전/신규 공시 원문을 대조하여 수치 및 계정과목 변경 분석 중...");
        const formData = new FormData();
        formData.append("file_a", fileA);
        formData.append("file_b", fileB);

        try {
            const response = await fetch(`${API_BASE}/diff`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "대사 처리에 실패했습니다.");
            }

            const data = await response.json();
            renderDiffResults(data.diff_results);
        } catch (error) {
            alert(`대사 에러: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    function renderDiffResults(diff) {
        diffResultsArea.classList.remove("hidden");

        // Set card summary metrics counts
        diffStatAdded.innerText = diff.added_accounts.length;
        diffStatDeleted.innerText = diff.deleted_accounts.length;
        diffStatModified.innerText = diff.modified_values.length;

        // 1. Render Modified Values
        diffTableModified.innerHTML = "";
        if (diff.modified_values.length === 0) {
            diffTableModified.innerHTML = "<div class='empty-state' style='padding: 20px;'><p>변동된 수치 내역이 없습니다.</p></div>";
        } else {
            const tbl = document.createElement("table");
            tbl.className = "xbrl-pivot-table";
            tbl.innerHTML = `
                <thead>
                    <tr>
                        <th>계정과목(한글)</th>
                        <th>계정과목(영어)</th>
                        <th>컨텍스트</th>
                        <th class="text-right">이전 값</th>
                        <th class="text-right">신규 값</th>
                        <th class="text-right">증감액 (차이)</th>
                        <th class="text-right">변동률 (%)</th>
                    </tr>
                </thead>
                <tbody>
                </tbody>
            `;
            const tbody = tbl.querySelector("tbody");
            diff.modified_values.forEach(v => {
                const tr = document.createElement("tr");
                const numDiff = v.difference;
                const sign = numDiff > 0 ? "+" : "";
                const valClass = numDiff > 0 ? "text-success" : (numDiff < 0 ? "text-error" : "");

                tr.innerHTML = `
                    <td><strong>${v.name_ko}</strong></td>
                    <td>${v.tag}</td>
                    <td><small>${v.context_id}</small></td>
                    <td class="text-right">${typeof v.value_old === 'number' ? v.value_old.toLocaleString() : v.value_old}</td>
                    <td class="text-right">${typeof v.value_new === 'number' ? v.value_new.toLocaleString() : v.value_new}</td>
                    <td class="text-right ${valClass}"><strong>${sign}${numDiff.toLocaleString()}</strong></td>
                    <td class="text-right ${valClass}">${v.pct_change}%</td>
                `;
                tbody.appendChild(tr);
            });
            diffTableModified.appendChild(tbl);
        }

        // 2. Render Added Accounts
        diffTableAdded.innerHTML = "";
        if (diff.added_accounts.length === 0) {
            diffTableAdded.innerHTML = "<div class='empty-state' style='padding: 20px;'><p>새로 추가된 과목이 없습니다.</p></div>";
        } else {
            const tbl = document.createElement("table");
            tbl.className = "xbrl-pivot-table";
            tbl.innerHTML = `
                <thead>
                    <tr>
                        <th>계정과목(한글)</th>
                        <th>설명/태그</th>
                    </tr>
                </thead>
                <tbody>
                </tbody>
            `;
            const tbody = tbl.querySelector("tbody");
            diff.added_accounts.forEach(v => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td><strong class="text-success"><i class="fa-solid fa-plus-circle"></i> ${v.name_ko}</strong></td>
                    <td><code>${v.tag}</code></td>
                `;
                tbody.appendChild(tr);
            });
            diffTableAdded.appendChild(tbl);
        }

        // 3. Render Deleted Accounts
        diffTableDeleted.innerHTML = "";
        if (diff.deleted_accounts.length === 0) {
            diffTableDeleted.innerHTML = "<div class='empty-state' style='padding: 20px;'><p>삭제된 과목이 없습니다.</p></div>";
        } else {
            const tbl = document.createElement("table");
            tbl.className = "xbrl-pivot-table";
            tbl.innerHTML = `
                <thead>
                    <tr>
                        <th>계정과목(한글)</th>
                        <th>설명/태그</th>
                    </tr>
                </thead>
                <tbody>
                </tbody>
            `;
            const tbody = tbl.querySelector("tbody");
            diff.deleted_accounts.forEach(v => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td><strong class="text-error"><i class="fa-solid fa-minus-circle"></i> ${v.name_ko}</strong></td>
                    <td><code>${v.tag}</code></td>
                `;
                tbody.appendChild(tr);
            });
            diffTableDeleted.appendChild(tbl);
        }
    }

    // 11. Parse DSD XML
    btnParseDsd.addEventListener("click", async () => {
        const file = dsdFileInput.files[0];
        if (!file) {
            alert("파싱할 DSD XML 서식 파일을 선택해주세요.");
            return;
        }

        showLoading("BeautifulSoup 기반 DSD 골격 구조 및 계품 정보 분석 중...");
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch(`${API_BASE}/parse-dsd`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "DSD 분석에 실패했습니다.");
            }

            const data = await response.json();
            renderDsdResults(data.dsd_rows);
        } catch (error) {
            alert(`DSD 분석 에러: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    function renderDsdResults(rows) {
        dsdResultsContainer.innerHTML = "";

        const tbl = document.createElement("table");
        tbl.className = "xbrl-pivot-table";
        tbl.innerHTML = `
            <thead>
                <tr>
                    <th>섹션/테이블</th>
                    <th>계정과목(한글)</th>
                    <th>레벨</th>
                    <th>매핑 태그/식별자</th>
                </tr>
            </thead>
            <tbody>
            </tbody>
        `;
        const tbody = tbl.querySelector("tbody");
        rows.forEach(r => {
            const tr = document.createElement("tr");

            // Indent based on hierarchy level
            const paddingLeft = r.level * 16;
            const indentStyle = `style="padding-left: ${paddingLeft + 12}px;"`;

            tr.innerHTML = `
                <td><small>${r.table_name || "공동 템플릿"}</small></td>
                <td ${indentStyle}>
                    ${r.level > 0 ? '└ ' : ''}
                    <strong>${r.name_ko}</strong>
                </td>
                <td><span class="badge" style="background-color: rgba(255,255,255,0.05); color: var(--text-secondary);">${r.level}</span></td>
                <td><code>${r.tag}</code></td>
            `;
            tbody.appendChild(tr);
        });

        dsdResultsContainer.appendChild(tbl);
    }

    // 12. Excel to XBRL Converter
    btnConvertExcel.addEventListener("click", async () => {
        const file = excelToXbrlInput.files[0];
        if (!file) {
            alert("XBRL로 재변환할 Excel (.xlsx) 파일을 선택해주세요.");
            return;
        }

        showLoading("Pandas/openpyxl을 통해 수치 및 차원 데이터를 XBRL 인프라로 재패키징 중...");
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch(`${API_BASE}/excel-to-xbrl`, {
                method: "POST",
                body: formData
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "변환 작업 처리에 실패했습니다.");
            }

            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = downloadUrl;
            a.download = `reconstructed_${file.name.replace(".xlsx", ".xml")}`;
            document.body.appendChild(a);
            a.click();
            a.remove();

            convertSuccessArea.classList.remove("hidden");
            setTimeout(() => {
                convertSuccessArea.classList.add("hidden");
            }, 6000);
        } catch (error) {
            alert(`변환 실패: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    // Loading overlay controls
    function showLoading(msg) {
        loadingMsg.innerText = msg;
        loadingOverlay.classList.remove("hidden");
    }

    function hideLoading() {
        loadingOverlay.classList.add("hidden");
    }
});
