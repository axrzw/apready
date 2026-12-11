# Resident Evil 7: the 0.5.0 world and client data, fixed

RE7_AP_World 0.5.0 has 15 locations in regions that don't exist (`Bunk Room`, `Attic`, `No 1 Engine Room`, `Detention
Room`), so they are never created but their items still go into the pool (+14 items). And two Bunk Room locations share
a name, so the Captain's Cabin Locker Key is dropped and the locker is unreachable. The client's `items.json` doesn't
have the key at all. Reported upstream: ElGrenier/RE7_AP_World#7, fixed by ElGrenier/RE7_AP_World#8 and
ElGrenier/RE7_AP_Client#5 (data only, no code).

- `release/residentevil7biohazard.apworld`: the 0.5.0 world with the fixed `data/locations.json` (sha256 e58e5859...).
  Kept under its module name, not a versioned one, so app versions without `github_file` `rename` install it right too.
- `release/client/items.json` + `locations.json`: copied over the official 0.5.0 client's
  `reframework/data/ArchipelagoRE7/` on every prepare (`always`), because the client step can rewrite them.

Host and every RE7 player must have both, or the 15 renamed locations never send. Both recipe steps are pinned to 0.5.0.
Tested: 8 seeds + Hardcore + 4- and 7-world multiworlds, 319 items = 319 locations, the key is a normal item.
When upstream releases the fix: point the recipe back at ElGrenier's releases and delete this port's steps (keep the files).
