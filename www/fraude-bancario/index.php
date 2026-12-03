<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="theme-color" content="#f4f7fb">
    <title>Detección de Fraude Bancario | Panel</title>
    <link rel="stylesheet" href="assets/css/estilos.css">
</head>
<body>
    <div class="app-shell">
        <header class="topbar">
            <a class="brand" href="#" aria-label="Inicio del panel de fraude">
                <span class="brand-mark" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none"><path d="M12 3 19 6v5c0 4.7-2.9 8.3-7 10-4.1-1.7-7-5.3-7-10V6l7-3Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="m9 12 2 2 4-4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                </span>
                <span class="brand-copy"><strong>Fraude<span>Watch</span></strong><small>MONITOREO TRANSACCIONAL</small></span>
            </a>
            <div class="topbar-right">
                <span class="simulation-pill"><span></span> Entorno de simulación</span>
                <span class="avatar" aria-label="Usuario administrador">AD</span>
            </div>
        </header>

        <main class="main-content">
            <section class="page-heading" aria-labelledby="page-title">
                <div>
                    <p class="eyebrow">CENTRO DE CONTROL <span class="eyebrow-line"></span></p>
                    <h1 id="page-title">Detección de Fraude Bancario</h1>
                    <p class="page-subtitle">Supervisa y simula transacciones con análisis asistido por inteligencia artificial.</p>
                </div>
                <div class="demo-note"><span class="info-icon" aria-hidden="true">i</span> Datos obtenidos desde la API</div>
            </section>

            <section class="panel client-selector-panel" aria-labelledby="client-selector-title">
                <div class="section-title-row">
                    <div class="section-heading">
                        <span class="step-number">01</span>
                        <div>
                            <h2 id="client-selector-title">Seleccionar cliente</h2>
                            <p>Busca un cliente para consultar su perfil y sus tarjetas.</p>
                        </div>
                    </div>
                    <span class="demo-tag">DATOS EN VIVO</span>
                </div>
                <label class="field-label" for="client-select">Cliente</label>
                <div class="select-wrap client-select-wrap">
                    <svg class="field-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="11" cy="8" r="3.5" stroke="currentColor" stroke-width="1.7"/><path d="M4.5 20c.4-3.1 2.8-5.2 6.5-5.2s6.1 2.1 6.5 5.2M19 8v6m-3-3h6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
                    <select id="client-select" name="cliente" aria-describedby="client-select-help">
                        <option value="">Selecciona un cliente para comenzar</option>
                    </select>
                    <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                </div>
                <span id="client-select-help" class="field-hint">La información del cliente aparecerá al seleccionarlo.</span>
            </section>

            <section id="client-profile" class="panel profile-panel is-hidden" aria-labelledby="profile-title" aria-live="polite">
                <div class="section-title-row profile-title-row">
                    <div class="section-heading">
                        <span class="step-number">02</span>
                        <div>
                            <h2 id="profile-title">Perfil del cliente</h2>
                            <p>Información general y productos asociados.</p>
                        </div>
                    </div>
                    <span class="customer-status"><span></span> Cliente activo</span>
                </div>
                <div class="customer-summary">
                    <div class="customer-avatar" id="customer-avatar" aria-hidden="true">VR</div>
                    <div class="customer-identity">
                        <h3 id="customer-name"></h3>
                        <span id="customer-id" class="customer-id"></span>
                    </div>
                    <div class="customer-meta">
                        <span class="meta-label">TARJETAS ASOCIADAS</span>
                        <strong id="customer-card-count">0</strong>
                    </div>
                </div>
                <div class="detail-grid">
                    <div class="detail-item"><span>Edad</span><strong id="customer-age"></strong></div>
                    <div class="detail-item"><span>Ciudad de residencia</span><strong id="customer-city"></strong></div>
                    <div class="detail-item"><span>País</span><strong id="customer-country"></strong></div>
                    <div class="detail-item"><span>Ingreso mensual</span><strong id="customer-income"></strong></div>
                    <div class="detail-item"><span>Fecha de registro</span><strong id="customer-registered"></strong></div>
                </div>

                <div class="cards-section">
                    <div class="subsection-heading">
                        <div><h3>Tarjetas de crédito</h3><p>Selecciona una tarjeta activa para la simulación.</p></div>
                        <span id="selected-card-label" class="selected-card-label">Ninguna seleccionada</span>
                    </div>
                    <div id="customer-cards" class="credit-card-list"></div>
                </div>
            </section>

            <div class="workspace-grid">
                <div class="main-column">
                    <section class="panel transaction-panel" aria-labelledby="transaction-title">
                        <div class="section-title-row">
                            <div class="section-heading">
                                <span class="step-number">03</span>
                                <div>
                                    <h2 id="transaction-title">Simulador de transacciones</h2>
                                    <p>Registra los datos de compra para preparar una evaluación.</p>
                                </div>
                            </div>
                            <span class="api-ready"><span></span> API no conectada</span>
                        </div>
                        <div id="form-prerequisite" class="prerequisite-message">
                            <span class="prerequisite-icon" aria-hidden="true">!</span>
                            Selecciona un cliente y una tarjeta activa para habilitar la simulación.
                        </div>
                        <form id="transaction-form" novalidate>
                            <div class="form-grid">
                                <div class="form-field form-field-wide">
                                    <label class="field-label" for="transaction-card">Tarjeta seleccionada <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="transaction-card" name="tarjeta" required disabled>
                                            <option value="">Primero selecciona un cliente</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="amount">Monto de compra <span class="required">*</span></label>
                                    <div class="input-with-prefix"><span>$</span><input id="amount" name="monto" type="number" min="1" step="1" placeholder="0" required inputmode="numeric"></div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="merchant">Comercio <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="merchant" name="comercio" required disabled>
                                            <option value="">Cargando comercios...</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="category">Categoría del comercio <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="category" name="categoria" required disabled>
                                            <option value="">Se completa al elegir comercio</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="location">Punto de venta o ubicación <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="location" name="ubicacion" required disabled>
                                            <option value="">Cargando puntos de venta...</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="channel">Canal de compra <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="channel" name="canal" required>
                                            <option value="">Selecciona un canal</option>
                                            <option value="POS">POS</option>
                                            <option value="Online">En línea</option>
                                            <option value="Contactless">Sin contacto</option>
                                            <option value="In-App">Aplicación</option>
                                            <option value="ATM">ATM</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                                <div class="form-field">
                                    <label class="field-label" for="device">Tipo de dispositivo <span class="required">*</span></label>
                                    <div class="select-wrap">
                                        <select id="device" name="dispositivo" required>
                                            <option value="">Selecciona un dispositivo</option>
                                            <option value="POS Terminal">Terminal POS</option>
                                            <option value="Android Phone">Teléfono Android</option>
                                            <option value="iPhone">iPhone</option>
                                            <option value="Windows PC">Computador Windows</option>
                                            <option value="Mac">Mac</option>
                                        </select>
                                        <svg class="select-chevron" viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m5 7.5 5 5 5-5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                    </div>
                                </div>
                            </div>
                            <p id="form-error" class="form-error is-hidden" role="alert"></p>
                            <div class="form-footer">
                                <span class="form-footnote"><span aria-hidden="true">ⓘ</span> Simulación local; no se realiza ningún cargo.</span>
                                <button id="simulate-button" class="primary-button" type="submit" disabled>
                                    Simular transacción
                                    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="M4 10h12m-5-5 5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                </button>
                            </div>
                        </form>
                    </section>

                    <section id="result-panel" class="panel result-panel is-hidden" aria-labelledby="result-title" aria-live="polite">
                        <div class="section-title-row">
                            <div class="section-heading">
                                <span class="step-number">04</span>
                                <div><h2 id="result-title">Resultado de la transacción</h2><p>Evaluación de la API de fraude.</p></div>
                            </div>
                            <span class="illustrative-tag">RESULTADO DE FASTAPI</span>
                        </div>
                        <div id="result-content"></div>
                        <p class="result-disclaimer">Este resultado se genera con reglas locales de demostración. No es una predicción de la red neuronal.</p>
                    </section>
                </div>

                <aside class="panel alerts-panel" aria-labelledby="alerts-title">
                    <div class="alerts-heading">
                        <div><p class="eyebrow">ACTIVIDAD RECIENTE</p><h2 id="alerts-title">Alertas recientes</h2></div>
                        <span id="alert-count" class="alert-count">0</span>
                    </div>
                    <div class="filter-tabs" role="group" aria-label="Filtrar alertas por decisión">
                        <button class="filter-tab is-active" type="button" data-filter="todas" aria-pressed="true">Todas</button>
                        <button class="filter-tab" type="button" data-filter="aprobada" aria-pressed="false">Aprobadas</button>
                        <button class="filter-tab" type="button" data-filter="revision" aria-pressed="false">En revisión</button>
                        <button class="filter-tab" type="button" data-filter="rechazada" aria-pressed="false">Rechazadas</button>
                    </div>
                    <div id="alerts-list" class="alerts-list"></div>
                    <div class="alerts-footer"><span class="live-dot"></span> Datos de FastAPI <span class="footer-divider">·</span> Actualización en vivo</div>
                </aside>
            </div>

            <footer class="page-footer">
                <span>FraudeWatch <span class="footer-divider">·</span> Proyecto académico</span>
                <span>API local <span class="footer-divider">·</span> FastAPI + SQL Server</span>
            </footer>
        </main>
    </div>
    <script src="assets/js/app.js" defer></script>
</body>
</html>
