// The adapter side of the protocol of WorkerEngineWrapper, for JavaScript.
import { createInterface } from 'node:readline';

export async function serve(getPairs) {
  for await (const line of createInterface({ input: process.stdin })) {
    let reply;
    try {
      reply = { result: getPairs(JSON.parse(line)) };
    } catch (error) {
      reply = { error: String(error) };
    }
    process.stdout.write(JSON.stringify(reply) + '\n');
  }
}
