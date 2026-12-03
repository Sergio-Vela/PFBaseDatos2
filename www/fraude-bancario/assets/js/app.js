(function () {
    'use strict';

    let selectedClient = null;
    let selectedCardId = '';
    let merchants = [];
    let pointsOfSale = [];
    let alerts = [];
    let activeAlertFilter = 'todas';
    let submitting = false;

    const clientSelect = document.getElementById('client-select');
    const profilePanel = document.getElementById('client-profile');
    const cardList = document.getElementById('customer-cards');
    const cardSelect = document.getElementById('transaction-card');
    const merchantSelect = document.getElementById('merchant');
    const categorySelect = document.getElementById('category');
    const posSelect = document.getElementById('location');
    const modelPosCitySelect = document.getElementById('model-pos-city');
    const modelPosCountrySelect = document.getElementById('model-pos-country');
    const form = document.getElementById('transaction-form');
    const simulateButton = document.getElementById('simulate-button');
    const prerequisite = document.getElementById('form-prerequisite');
    const formError = document.getElementById('form-error');
    const resultPanel = document.getElementById('result-panel');
    const resultContent = document.getElementById('result-content');
    const alertsList = document.getElementById('alerts-list');
    const alertCount = document.getElementById('alert-count');
    const apiReady = document.querySelector('.api-ready');

    const currencyCop = new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        maximumFractionDigits: 0
    });
    const currencyUsd = new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        maximumFractionDigits: 2
    });

    async function apiGet(action, params) {
        const query = new URLSearchParams(params || {});
        query.set('accion', action);
        const response = await fetch('api/proxy.php?' + query.toString(), {
            headers: { 'Accept': 'application/json' }
        });
        let payload;
        try {
            payload = await response.json();
        } catch (error) {
            throw new Error('La respuesta del servidor no contiene JSON valido.');
        }
        if (!response.ok) {
            throw new Error(payload.message || 'FastAPI no pudo completar la solicitud.');
        }
        if (!payload.success) {
            throw new Error(payload.message || 'No fue posible completar la solicitud.');
        }
        return payload.data;
    }

    function escapeHtml(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, function (character) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[character];
        });
    }

    function formatDate(value) {
        if (!value) return 'No disponible';
        const date = new Date(String(value).replace(' ', 'T'));
        if (Number.isNaN(date.getTime())) return String(value);
        return new Intl.DateTimeFormat('es-CO', {
            year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC'
        }).format(date);
    }

    function formatDateTime(value) {
        if (!value) return 'No disponible';
        const date = new Date(String(value).replace(' ', 'T'));
        if (Number.isNaN(date.getTime())) return String(value);
        return new Intl.DateTimeFormat('es-CO', {
            dateStyle: 'medium', timeStyle: 'short'
        }).format(date);
    }

    function getInitials(client) {
        const name = client.nombre || client.full_name || client.name;
        if (!name) return 'CL';
        return String(name).split(/\s+/).slice(0, 2).map(function (part) {
            return part.charAt(0);
        }).join('').toUpperCase();
    }

    function showFormError(message) {
        formError.textContent = message;
        formError.classList.remove('is-hidden');
    }

    function setApiStatus(message, connected) {
        apiReady.innerHTML = '<span></span> ' + escapeHtml(message);
        apiReady.querySelector('span').style.background = connected ? '#38a979' : '#bac3d0';
    }

    async function loadClients() {
        clientSelect.innerHTML = '<option value="">Cargando clientes...</option>';
        clientSelect.disabled = true;
        try {
            const clients = await apiGet('clientes');
            if (!Array.isArray(clients) || clients.length === 0) {
                clientSelect.innerHTML = '<option value="">No existen clientes registrados</option>';
                setApiStatus('API conectada', true);
                return;
            }
            clientSelect.innerHTML = '<option value="">Selecciona un cliente para comenzar</option>';
            clients.forEach(function (client) {
                const id = client.customer_id;
                const option = document.createElement('option');
                option.value = String(id);
                option.textContent = 'Cliente ' + id;
                clientSelect.appendChild(option);
            });
            clientSelect.disabled = false;
            setApiStatus('API conectada', true);
        } catch (error) {
            clientSelect.innerHTML = '<option value="">API no disponible</option>';
            clientSelect.disabled = true;
            setApiStatus('API no disponible', false);
            showFormError(error.message);
        }
    }

    async function loadReferenceData() {
        try {
            [merchants, pointsOfSale] = await Promise.all([
                apiGet('comercios'),
                apiGet('puntos-venta')
            ]);

            merchantSelect.innerHTML = '<option value="">Selecciona un comercio</option>';
            merchants.forEach(function (merchant) {
                const option = document.createElement('option');
                option.value = String(merchant.comercio_id);
                option.textContent = merchant.nombre_comercio || ('Comercio ' + merchant.comercio_id);
                merchantSelect.appendChild(option);
            });
            merchantSelect.disabled = false;
            populateCategories();
            populatePointsOfSale();
        } catch (error) {
            merchantSelect.innerHTML = '<option value="">No fue posible cargar comercios</option>';
            posSelect.innerHTML = '<option value="">No fue posible cargar puntos de venta</option>';
            merchantSelect.disabled = true;
            posSelect.disabled = true;
            showFormError(error.message);
        }
    }

    function populatePointsOfSale() {
        posSelect.innerHTML = '<option value="">Selecciona un punto de venta</option>';
        pointsOfSale.forEach(function (pos) {
            const option = document.createElement('option');
            option.value = pos.pos_id;
            const place = [pos.ciudad, pos.pais].filter(Boolean).join(', ');
            option.textContent = pos.pos_id + (place ? ' · ' + place : '');
            posSelect.appendChild(option);
        });
        posSelect.disabled = pointsOfSale.length === 0;
        populateDistinctOptions(modelPosCitySelect, pointsOfSale.map(function (pos) { return pos.ciudad; }), 'Selecciona ciudad POS');
        populateDistinctOptions(modelPosCountrySelect, pointsOfSale.map(function (pos) { return pos.pais; }), 'Selecciona país POS');
    }

    function populateDistinctOptions(select, values, placeholder) {
        const distinct = Array.from(new Set(values.filter(Boolean))).sort();
        select.innerHTML = '<option value="">' + escapeHtml(placeholder) + '</option>';
        distinct.forEach(function (value) {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            select.appendChild(option);
        });
        select.disabled = distinct.length === 0;
    }

    function populateCategories() {
        const categories = Array.from(new Set(merchants.map(function (merchant) {
            return merchant.categoria;
        }).filter(Boolean))).sort();
        categorySelect.innerHTML = '<option value="">Selecciona categoría</option>';
        categories.forEach(function (category) {
            const option = document.createElement('option');
            option.value = category;
            option.textContent = category;
            categorySelect.appendChild(option);
        });
        categorySelect.disabled = categories.length === 0;
    }

    async function loadClient(clientId) {
        selectedClient = null;
        selectedCardId = '';
        profilePanel.classList.add('is-hidden');
        try {
            const [client, cards] = await Promise.all([
                apiGet('cliente', { customer_id: clientId }),
                apiGet('tarjetas', { customer_id: clientId })
            ]);
            const displayName = client.nombre || client.full_name || client.name || ('Cliente ' + client.customer_id);
            selectedClient = {
                id: client.customer_id,
                nombre: displayName,
                edad: client.edad,
                ciudad: client.ciudad_residencia,
                pais: client.pais_residencia,
                ingresoMensual: client.ingreso_mensual,
                fechaRegistro: client.fecha_alta,
                tarjetas: cards.map(function (card) {
                    const bloqueada = card.bloqueada === true || card.bloqueada === 1 || card.bloqueada === '1';
                    return {
                        id: card.card_id,
                        tipo: card.card_type,
                        limite: card.limite_credito,
                        vencimiento: card.fecha_vencimiento,
                        activa: card.activa === true || card.activa === 1 || card.activa === '1',
                        bloqueada: bloqueada,
                        estado: (!card.activa || bloqueada) ? 'bloqueada' : 'activa'
                    };
                })
            };
            renderClient();
        } catch (error) {
            showFormError(error.message);
        }
    }

    function renderClient() {
        document.getElementById('customer-avatar').textContent = getInitials(selectedClient);
        document.getElementById('customer-name').textContent = selectedClient.nombre;
        document.getElementById('customer-id').textContent = 'ID de cliente · ' + selectedClient.id;
        document.getElementById('customer-card-count').textContent = String(selectedClient.tarjetas.length).padStart(2, '0');
        document.getElementById('customer-age').textContent = selectedClient.edad == null ? 'No disponible' : selectedClient.edad + ' años';
        document.getElementById('customer-city').textContent = selectedClient.ciudad || 'No disponible';
        document.getElementById('customer-country').textContent = selectedClient.pais || 'No disponible';
        document.getElementById('customer-income').textContent = selectedClient.ingresoMensual == null
            ? 'No disponible'
            : currencyCop.format(Number(selectedClient.ingresoMensual));
        document.getElementById('customer-registered').textContent = formatDate(selectedClient.fechaRegistro);
        profilePanel.classList.remove('is-hidden');
        renderCards();
        renderCardOptions();
        updateFormAvailability();
    }

    function renderCards() {
        cardList.replaceChildren();
        if (selectedClient.tarjetas.length === 0) {
            const empty = document.createElement('p');
            empty.className = 'empty-alerts';
            empty.textContent = 'Este cliente no tiene tarjetas registradas.';
            cardList.appendChild(empty);
            document.getElementById('selected-card-label').textContent = 'Ninguna seleccionada';
            return;
        }

        selectedClient.tarjetas.forEach(function (card) {
            const isBlocked = card.estado !== 'activa';
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'credit-card' + (card.id === selectedCardId ? ' is-selected' : '') + (isBlocked ? ' is-blocked' : '');
            button.disabled = isBlocked;
            button.innerHTML =
                '<span class="card-topline"><span class="card-chip" aria-hidden="true">◆</span><span class="card-state ' + (isBlocked ? 'blocked' : 'active') + '"><span></span>' + (isBlocked ? 'Bloqueada' : 'Activa') + '</span></span>' +
                '<span class="card-number">' + escapeHtml(card.id) + '</span>' +
                '<span class="card-type">' + escapeHtml(card.tipo || 'Tipo no disponible') + '</span>' +
                '<span class="card-bottom"><span><small>LIMITE DE CREDITO</small><strong>' + escapeHtml(card.limite == null ? 'No disponible' : currencyCop.format(Number(card.limite))) + '</strong></span><span><small>VENCE</small><strong>' + escapeHtml(formatDate(card.vencimiento)) + '</strong></span></span>' +
                (card.id === selectedCardId ? '<span class="card-check" aria-hidden="true">✓</span>' : '');
            button.addEventListener('click', function () {
                if (card.estado !== 'activa') {
                    showFormError('La tarjeta seleccionada esta bloqueada.');
                    return;
                }
                selectedCardId = card.id;
                cardSelect.value = card.id;
                document.getElementById('selected-card-label').textContent = 'Tarjeta ' + card.id;
                renderCards();
                updateFormAvailability();
            });
            cardList.appendChild(button);
        });
    }

    function renderCardOptions() {
        cardSelect.innerHTML = '<option value="">Selecciona una tarjeta activa</option>';
        selectedClient.tarjetas.forEach(function (card) {
            if (card.estado === 'activa') {
                const option = document.createElement('option');
                option.value = card.id;
                option.textContent = (card.tipo || 'Tarjeta') + ' ' + card.id;
                cardSelect.appendChild(option);
            }
        });
        cardSelect.value = selectedCardId;
        cardSelect.disabled = !selectedClient.tarjetas.some(function (card) { return card.estado === 'activa'; });
    }

    function updateFormAvailability() {
        const hasActiveCard = Boolean(selectedClient && selectedClient.tarjetas.some(function (card) {
            return card.estado === 'activa';
        }));
        const canSimulate = Boolean(selectedClient && selectedCardId && hasActiveCard && !submitting);
        prerequisite.classList.toggle('is-hidden', canSimulate);
        if (!selectedClient) {
            prerequisite.textContent = 'Selecciona un cliente y una tarjeta activa para habilitar la simulacion.';
        } else if (!hasActiveCard) {
            prerequisite.textContent = 'Este cliente no tiene tarjetas disponibles para realizar compras.';
        } else {
            prerequisite.textContent = 'Selecciona un cliente y una tarjeta activa para habilitar la simulacion.';
        }
        simulateButton.disabled = !canSimulate;
    }

    function renderResult(result) {
        const decision = result.decision;
        const visualClass = decision === 'APPROVE' ? 'aprobada' : decision === 'REVIEW' ? 'revision' : 'rechazada';
        const title = decision === 'APPROVE' ? 'Aprobada' : decision === 'REVIEW' ? 'Revision' : 'Rechazada y tarjeta bloqueada';
        const riskPercent = (Number(result.risk_score) * 100).toFixed(2);
        resultContent.innerHTML =
            '<div class="result-banner result-' + visualClass + '">' +
            '<span class="result-symbol" aria-hidden="true">' + (decision === 'APPROVE' ? '✓' : decision === 'REVIEW' ? '!' : '×') + '</span>' +
            '<div><span class="result-overline">DECISION DE FASTAPI</span><strong>' + escapeHtml(title) + '</strong></div>' +
            '<span class="risk-score"><strong>' + escapeHtml(riskPercent) + '%</strong><small>RIESGO</small></span></div>' +
            '<div class="result-details">' +
            '<div><span>Identificador</span><strong>' + escapeHtml(result.transaction_id) + '</strong></div>' +
            '<div><span>Cliente</span><strong>' + escapeHtml(result.customer_id) + '</strong></div>' +
            '<div><span>Tarjeta</span><strong>' + escapeHtml(result.card_id) + '</strong></div>' +
            '<div><span>Monto</span><strong>' + escapeHtml(currencyUsd.format(Number(result.amount_usd))) + '</strong></div>' +
            '<div><span>Estado de tarjeta</span><strong>' + escapeHtml(result.card_status) + '</strong></div>' +
            '<div><span>Estado del mensaje</span><strong>' + escapeHtml(result.message_status) + '</strong></div>' +
            '<div><span>Fecha y hora</span><strong>' + escapeHtml(formatDateTime(result.fecha_hora)) + '</strong></div>' +
            '</div><p class="result-explanation">' + escapeHtml(result.message) + '</p>';
        resultPanel.classList.remove('is-hidden');
        resultPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function renderAlerts() {
        const filtered = activeAlertFilter === 'todas'
            ? alerts
            : alerts.filter(function (alert) {
                if (activeAlertFilter === 'aprobada') return alert.decision === 'APPROVE';
                if (activeAlertFilter === 'revision') return alert.decision === 'REVIEW';
                return alert.decision === 'REJECT_AND_BLOCK';
            });
        alertCount.textContent = String(alerts.length).padStart(2, '0');
        alertsList.replaceChildren();
        if (filtered.length === 0) {
            const empty = document.createElement('p');
            empty.className = 'empty-alerts';
            empty.textContent = 'No hay alertas para este filtro.';
            alertsList.appendChild(empty);
            return;
        }
        filtered.forEach(function (alert) {
            const decisionKey = alert.decision === 'APPROVE' ? 'aprobada' : alert.decision === 'REVIEW' ? 'revision' : 'rechazada';
            const label = decisionKey === 'aprobada' ? 'Aprobada' : decisionKey === 'revision' ? 'Revision' : 'Rechazada';
            const item = document.createElement('article');
            item.className = 'alert-item';
            item.innerHTML =
                '<div class="alert-item-top"><span class="alert-time">' + escapeHtml(formatDateTime(alert.fecha_hora)) + '</span><span class="decision-badge badge-' + decisionKey + '">' + label + '</span></div>' +
                '<strong class="alert-client">Cliente ' + escapeHtml(alert.customer_id) + '</strong>' +
                '<span class="alert-merchant">Transaccion ' + escapeHtml(alert.transaction_simulada_id) + ' <span>·</span> ' + escapeHtml(alert.card_id) + '</span>' +
                '<p class="alert-message">' + escapeHtml(alert.description || 'Mensaje no disponible.') + '</p>' +
                '<div class="alert-item-bottom"><strong>' + escapeHtml(alert.message_status || alert.estado || 'PENDING') + '</strong><span>Riesgo <b class="risk-' + decisionKey + '">' + (Number(alert.risk_score) * 100).toFixed(2) + '%</b></span></div>';
            alertsList.appendChild(item);
        });
    }

    async function loadAlerts() {
        try {
            alerts = await apiGet('alertas');
            renderAlerts();
        } catch (error) {
            alerts = [];
            renderAlerts();
            showFormError(error.message);
        }
    }

    async function handleSubmit(event) {
        event.preventDefault();
        formError.classList.add('is-hidden');
        if (submitting) return;
        if (!selectedClient) {
            showFormError('Selecciona un cliente antes de simular la transaccion.');
            return;
        }
        if (!selectedCardId) {
            showFormError('Selecciona una tarjeta activa para continuar.');
            return;
        }
        if (!form.reportValidity()) return;

        const card = selectedClient.tarjetas.find(function (item) { return item.id === selectedCardId; });
        if (!card || card.estado !== 'activa') {
            showFormError('La tarjeta seleccionada no esta activa.');
            return;
        }

        const amount = Number(document.getElementById('amount').value);
        const merchantId = merchantSelect.value;
        const posId = posSelect.value;
        const merchant = merchants.find(function (item) { return String(item.comercio_id) === merchantId; });
        if (!merchant || !posId) {
            showFormError('Selecciona un comercio y un punto de venta reales.');
            return;
        }

        function numericValue(id) {
            return Number(document.getElementById(id).value);
        }

        function booleanValue(name) {
            return form.querySelector('input[name="' + name + '"]:checked').value === 'true';
        }

        const payload = {
            customer_id: selectedClient.id,
            card_id: selectedCardId,
            pos_id: posId,
            amount_usd: amount,
            account_balance_usd: numericValue('account-balance'),
            device_type: document.getElementById('device').value,
            channel: document.getElementById('channel').value,
            merchant_category: categorySelect.value,
            moneda: document.getElementById('currency').value,
            is_new_merchant: Number(form.querySelector('input[name="is_new_merchant"]:checked').value),
            used_vpn: Number(form.querySelector('input[name="used_vpn"]:checked').value),
            ip_country_mismatch: Number(form.querySelector('input[name="ip_country_mismatch"]:checked').value),
            billing_shipping_mismatch: Number(form.querySelector('input[name="billing_shipping_mismatch"]:checked').value),
            cvv_retry_count: numericValue('cvv-retries'),
            merchant_risk_score: numericValue('merchant-risk'),
            prior_disputes: numericValue('prior-disputes'),
            distance_from_home_km: numericValue('distance-home'),
            velocity_score: numericValue('velocity-score'),
            fecha_hora_transaccion: new Date().toISOString(),
            variables_modelo: {
                hours_since_last_txn: numericValue('hours-since-last'),
                txn_count_last_24h: numericValue('txn-count-24h'),
                time_of_day_hour: numericValue('time-of-day'),
                antiguedad_cliente_dias: numericValue('customer-age-days'),
                antiguedad_tarjeta_dias: numericValue('card-age-days'),
                dias_para_vencimiento: numericValue('card-expiry-days'),
                gap_horas: numericValue('gap-hours'),
                hist_conteo_previo: numericValue('history-count'),
                hist_tiene_historial: booleanValue('hist_tiene_historial'),
                hist_gap_promedio: numericValue('history-gap'),
                hist_monto_promedio: numericValue('history-amount-avg'),
                hist_monto_std: numericValue('history-amount-std'),
                hist_operaciones_por_dia: numericValue('history-ops-day'),
                hist_ciudad_ya_vista: booleanValue('hist_ciudad_ya_vista'),
                hist_pais_ya_visto: booleanValue('hist_pais_ya_visto'),
                hist_categoria_ya_vista: booleanValue('hist_categoria_ya_vista'),
                hist_hora_ya_vista: booleanValue('hist_hora_ya_vista'),
                hist_monto_maximo: numericValue('history-max-amount'),
                hist_lat_anterior: numericValue('history-lat'),
                hist_lon_anterior: numericValue('history-lon'),
                day_of_week: document.getElementById('day-of-week').value,
                pos_ciudad: modelPosCitySelect.value,
                pos_pais: modelPosCountrySelect.value,
                nombre_comercio: merchant.nombre_comercio
            }
        };

        submitting = true;
        simulateButton.disabled = true;
        simulateButton.textContent = 'Procesando...';
        try {
            const response = await fetch('api/proxy.php?accion=simular', {
                method: 'POST',
                headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            let data;
            try {
                data = await response.json();
            } catch (error) {
                throw new Error('La respuesta del servidor no contiene JSON valido.');
            }
            if (!response.ok || !data.success) {
                throw new Error(data.message || 'FastAPI no pudo simular la transaccion.');
            }
            renderResult(data.data);
            await Promise.all([
                loadClient(selectedClient.id),
                loadAlerts()
            ]);
        } catch (error) {
            showFormError(error.message);
        } finally {
            submitting = false;
            simulateButton.textContent = 'Simular transaccion';
            updateFormAvailability();
        }
    }

    clientSelect.addEventListener('change', function () {
        if (!clientSelect.value) {
            selectedClient = null;
            selectedCardId = '';
            profilePanel.classList.add('is-hidden');
            cardSelect.innerHTML = '<option value="">Primero selecciona un cliente</option>';
            cardSelect.disabled = true;
            updateFormAvailability();
            return;
        }
        loadClient(Number(clientSelect.value));
    });

    cardSelect.addEventListener('change', function () {
        selectedCardId = cardSelect.value;
        document.getElementById('selected-card-label').textContent = selectedCardId ? 'Tarjeta ' + selectedCardId : 'Ninguna seleccionada';
        renderCards();
        updateFormAvailability();
    });

    merchantSelect.addEventListener('change', function () {
        const merchant = merchants.find(function (item) { return String(item.comercio_id) === merchantSelect.value; });
        if (merchant) {
            categorySelect.value = merchant.categoria || '';
            document.getElementById('merchant-risk').value = merchant.nivel_riesgo == null
                ? '0'
                : String(merchant.nivel_riesgo);
        }
    });

    posSelect.addEventListener('change', function () {
        const pos = pointsOfSale.find(function (item) { return String(item.pos_id) === posSelect.value; });
        if (pos) {
            modelPosCitySelect.value = pos.ciudad || '';
            modelPosCountrySelect.value = pos.pais || '';
        }
    });

    form.addEventListener('submit', handleSubmit);

    document.querySelectorAll('.filter-tab').forEach(function (button) {
        button.addEventListener('click', function () {
            activeAlertFilter = button.dataset.filter;
            document.querySelectorAll('.filter-tab').forEach(function (tab) {
                const active = tab === button;
                tab.classList.toggle('is-active', active);
                tab.setAttribute('aria-pressed', active ? 'true' : 'false');
            });
            renderAlerts();
        });
    });

    loadClients();
    loadReferenceData();
    loadAlerts();
    updateFormAvailability();
    const nowUtc = new Date();
    const weekdays = ['Domingo', 'Lunes', 'Martes', 'Miercoles', 'Jueves', 'Viernes', 'Sabado'];
    document.getElementById('time-of-day').value = String(nowUtc.getUTCHours());
    document.getElementById('day-of-week').value = weekdays[nowUtc.getUTCDay()];
}());
