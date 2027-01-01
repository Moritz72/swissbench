<?php
// One JSON request per line on stdin, one JSON reply per line on stdout.
declare(strict_types=1);

require dirname(__DIR__, 2).'/.engines/src/openpairing-php/vendor/autoload.php';

use OpenPairing\Engine\Burstein\BursteinPairingEngine;
use OpenPairing\Engine\Dutch\DutchPairingEngine;
use OpenPairing\Format\Trf\Trf2026Codec;

while (($line = fgets(STDIN)) !== false) {
    try {
        $request = json_decode($line, true, 512, JSON_THROW_ON_ERROR);
        // The library insists on a tournament name and on the pairing system.
        $header = "012 swissbench\r\n192 FIDE_".strtoupper($request['method'])."\r\n";
        // It also rejects player lines without any rounds unless they are padded.
        $text = preg_replace_callback(
            '/^001[^\r\n]*/m',
            static fn (array $line): string => str_pad($line[0], 89),
            file_get_contents($request['trf_file']),
        );
        $state = (new Trf2026Codec())->decode($header.$text);
        $engine = $request['method'] === 'burstein' ? new BursteinPairingEngine() : new DutchPairingEngine();
        $result = $engine->pair($state);
        $pairs = [];
        if ($result->unpairedPlayerIds === []) {
            foreach ($result->tables as $table) {
                $pairs[] = [$table->whitePlayerId, $table->blackPlayerId];
            }
            if ($result->byePlayerId !== null) {
                $pairs[] = [$result->byePlayerId, 0];
            }
        }
        $reply = ['result' => $pairs];
    } catch (Throwable $error) {
        $reply = ['error' => $error->getMessage()];
    }
    fwrite(STDOUT, json_encode($reply)."\n");
    fflush(STDOUT);
}
