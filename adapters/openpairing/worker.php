<?php

// The adapter side of the protocol of WorkerEngineWrapper. The library reads the
// TRF file itself.
declare(strict_types=1);

require dirname(__DIR__, 2).'/.engines/src/openpairing-php/vendor/autoload.php';

use OpenPairing\Engine\Burstein\BursteinPairingEngine;
use OpenPairing\Engine\Dutch\DutchPairingEngine;
use OpenPairing\Format\Trf\Trf2026Codec;

function readTrf(string $path, string $method): string
{
    // The library insists on a tournament name and on the pairing system.
    $header = "012 swissbench\r\n192 FIDE_".strtoupper($method)."\r\n";
    // It also rejects player lines without any rounds unless they are padded.
    $text = preg_replace_callback(
        '/^001[^\r\n]*/m',
        static fn (array $match): string => str_pad($match[0], 89),
        file_get_contents($path),
    );

    return $header.$text;
}

function getPairs(array $request): array
{
    $state = (new Trf2026Codec())->decode(readTrf($request['trf_file'], $request['method']));
    $engine = $request['method'] === 'burstein' ? new BursteinPairingEngine() : new DutchPairingEngine();
    $result = $engine->pair($state);

    // No legal pairing exists.
    if ($result->unpairedPlayerIds !== []) {
        return [];
    }

    $pairs = [];
    foreach ($result->tables as $table) {
        $pairs[] = [$table->whitePlayerId, $table->blackPlayerId];
    }
    if ($result->byePlayerId !== null) {
        $pairs[] = [$result->byePlayerId, 0];
    }

    return $pairs;
}

while (($line = fgets(STDIN)) !== false) {
    try {
        $reply = ['result' => getPairs(json_decode($line, true, 512, JSON_THROW_ON_ERROR))];
    } catch (Throwable $error) {
        $reply = ['error' => $error->getMessage()];
    }
    fwrite(STDOUT, json_encode($reply)."\n");
    fflush(STDOUT);
}
