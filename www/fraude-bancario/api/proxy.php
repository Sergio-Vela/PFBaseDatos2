<?php
declare(strict_types=1);

require_once __DIR__ . '/config.php';

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

function responder(int $status, array $payload): void
{
    http_response_code($status);
    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

function clienteError(string $mensaje, int $httpStatus = 502): array
{
    return [
        'success' => false,
        'message' => $mensaje,
    ];
}

function solicitudFastApi(string $metodo, string $ruta, ?array $consulta = null, ?array $cuerpo = null): array
{
    if (!function_exists('curl_init')) {
        return [
            'http_status' => 500,
            'body' => clienteError('La extension cURL de PHP no esta disponible.', 500),
        ];
    }

    $url = FASTAPI_BASE_URL . $ruta;
    if (!empty($consulta)) {
        $url .= '?' . http_build_query($consulta);
    }

    $ch = curl_init();
    curl_setopt_array($ch, [
        CURLOPT_URL => $url,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_CONNECTTIMEOUT => 5,
        CURLOPT_TIMEOUT => 30,
        CURLOPT_HTTPHEADER => ['Accept: application/json'],
        CURLOPT_CUSTOMREQUEST => $metodo,
    ]);

    if ($metodo === 'POST') {
        curl_setopt($ch, CURLOPT_HTTPHEADER, [
            'Accept: application/json',
            'Content-Type: application/json',
        ]);
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($cuerpo, JSON_UNESCAPED_UNICODE));
    }

    $respuesta = curl_exec($ch);
    $error = curl_error($ch);
    $httpStatus = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);

    if ($respuesta === false || $error !== '') {
        return [
            'http_status' => 502,
            'body' => clienteError('FastAPI no esta disponible.', 502),
        ];
    }

    $datos = json_decode($respuesta, true);
    if (!is_array($datos)) {
        return [
            'http_status' => 502,
            'body' => clienteError('FastAPI devolvio una respuesta invalida.', 502),
        ];
    }

    return [
        'http_status' => $httpStatus,
        'body' => $datos,
    ];
}

$accion = (string) ($_GET['accion'] ?? '');

$rutasPermitidas = [
    'clientes',
    'cliente',
    'tarjetas',
    'comercios',
    'puntos-venta',
    'alertas',
    'simular',
];

if (!in_array($accion, $rutasPermitidas, true)) {
    responder(400, clienteError('Accion no permitida.'));
}

switch ($accion) {
    case 'clientes':
        $resultado = solicitudFastApi('GET', '/clientes');
        break;

    case 'cliente':
        $customerId = filter_input(INPUT_GET, 'customer_id', FILTER_VALIDATE_INT);
        if (!$customerId || $customerId < 1) {
            responder(400, clienteError('Identificador de cliente invalido.'));
        }
        $resultado = solicitudFastApi('GET', '/clientes/' . $customerId);
        break;

    case 'tarjetas':
        $customerId = filter_input(INPUT_GET, 'customer_id', FILTER_VALIDATE_INT);
        if (!$customerId || $customerId < 1) {
            responder(400, clienteError('Identificador de cliente invalido.'));
        }
        $resultado = solicitudFastApi('GET', '/clientes/' . $customerId . '/tarjetas');
        break;

    case 'comercios':
        $resultado = solicitudFastApi('GET', '/comercios');
        break;

    case 'puntos-venta':
        $resultado = solicitudFastApi('GET', '/puntos-venta');
        break;

    case 'alertas':
        $consulta = [];
        foreach (['customer_id', 'card_id', 'decision'] as $campo) {
            $valor = $_GET[$campo] ?? null;
            if (is_string($valor) && $valor !== '') {
                $consulta[$campo] = $valor;
            }
        }
        $resultado = solicitudFastApi('GET', '/alertas', $consulta);
        break;

    case 'simular':
        $entrada = json_decode((string) file_get_contents('php://input'), true);
        if (!is_array($entrada)) {
            responder(400, clienteError('El cuerpo JSON no es valido.'));
        }
        $resultado = solicitudFastApi('POST', '/transacciones/simular', null, $entrada);
        break;
}

$status = $resultado['http_status'];
$body = $resultado['body'];

if ($status < 200 || $status >= 300) {
    if (is_array($body) && isset($body['detail']) && is_string($body['detail'])) {
        responder($status >= 400 && $status < 600 ? $status : 502, [
            'success' => false,
            'message' => $body['detail'],
        ]);
    }
    responder($status >= 400 && $status < 600 ? $status : 502, $body);
}

responder(200, [
    'success' => true,
    'data' => $body,
]);
