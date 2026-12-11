/** Fausse API : renvoie ce qu'elle a reçu, pour vérifier ce que le site transmet. */
import { createServer } from "node:http";

createServer(async (demande, reponse) => {
  let corps = "";
  for await (const morceau of demande) corps += morceau;
  const { origin, cookie } = demande.headers;
  reponse.setHeader("Content-Type", "application/json");
  reponse.setHeader("Set-Cookie", "session=essai; Path=/; HttpOnly; SameSite=Lax");
  reponse.end(
    JSON.stringify({
      methode: demande.method,
      chemin: demande.url,
      corps,
      origin,
      cookie,
      taille: demande.headers["content-length"],
    }),
  );
}).listen(Number(process.argv[2]), "127.0.0.1");
