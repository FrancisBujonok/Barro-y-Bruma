using System.Collections.Generic;
using System.Globalization;
using BrumaPx.Characters;
using BrumaPx.Dialogue;
using BrumaPx.Player;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.World
{
    /// <summary>
    /// Chapter one, stage 5 (claude/capitulo-1-logica.md):
    /// - What each jump does to the world. The enemy markers with a phase in the map tool (1 or 2) come with that
    ///   jump: Stage5 brings their groups near the hero once the jump has happened (MapWorld.SpawnPhaseGroup) and
    ///   they stay dead like the rest. Patches of Bruma that do not go away grow on the land with each jump.
    /// - The Rey Sapo's remains: its body stays where it fell and is searched like furniture for its gland and its
    ///   hide (MapWorld.RollLoot "reysapo"); after loading, the same body is laid down again where it died. The
    ///   healer turns the gland into the elixir of bile, a cure for the whole body. The hide goes on to chapter 2.
    /// - The summary of the chapter: one line per NPC, shown by ChapterEnd after the end text.
    /// </summary>
    public static class Stage5
    {
        public const string RestosPrefix = "sapo_restos:", GlandulaDada = "sapo_glandula_dada";
        public const string GlandItem = "glandula_sapo", HideItem = "cuero_sapo", ElixirItem = "elixir_bilis";
        const string BossName = "Jefe Rey Sapo";

        /// <summary>A patch of Bruma that comes with a jump and stays: thick air the hero should not stand in.</summary>
        struct Focus
        {
            public Vector3 at;
            public float radius, density;
            public int jump;
            public string name;
            public Focus(float x, float z, float r, float d, int j, string n) { at = new Vector3(x, 0f, z); radius = r; density = d; jump = j; name = n; }
        }

        static readonly Focus[] Foci =
        {
            // jump 1: where the dead lie
            new Focus(-32.7f, -58.6f, 6f, 0.7f, 1, "Bruma de los colgados"),
            new Focus(169f, 19f, 7f, 0.75f, 1, "Bruma de la fosa"),
            new Focus(195f, 92f, 5.5f, 0.6f, 1, "Bruma del camino"),
            // jump 2: it reaches the people
            new Focus(214f, 158f, 6f, 0.7f, 2, "Bruma junto a Cenizal"),      // north of the houses, outside the village
            new Focus(82f, 112f, 5f, 0.6f, 2, "Bruma del río"),
            new Focus(-12f, 104f, 6f, 0.7f, 2, "Bruma de la torre"),
            new Focus(90f, 60f, 5f, 0.6f, 2, "Bruma del molino"),
        };

        static readonly Dictionary<string, GameObject> _groups = new Dictionary<string, GameObject>();
        static GameObject[] _foci = new GameObject[Foci.Length];
        static int _fociJump = -1, _fociNights = -1;
        static GameObject _remains;
        static float _scanAt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            _groups.Clear();
            _foci = new GameObject[Foci.Length];
            _fociJump = -1;
            _remains = null;
            _scanAt = 0f;
        }

        static bool Has(string f) { return ChapterState.Has(f); }

        static float Flat(Vector3 a, Vector3 b) { a.y = 0f; b.y = 0f; return Vector3.Distance(a, b); }

        // ------------------------------------------------------------------------------------------ jumps

        public static void OnJumped(int jump)
        {
            // behind the black: the patches are laid again at the new density; the groups come at the next look
            _fociJump = -1;
            _scanAt = 0f;
        }

        public static void Expect()
        {
            if (ChapterState.Jump >= 1)
            {
                Journal.Expect("bruma_camino", Foci[2].at, 12f, "Bruma que no se va",
                    "En el camino a Cenizal la Bruma se juntó en el suelo y no se levanta. Cruzarla me quita el aliento. En los colgados y en la fosa debe ser peor.");
                Journal.Expect("bruma_fosa", Foci[1].at, 14f, "La fosa",
                    "Sobre la fosa común la Bruma es espesa como leche. Los muertos de abajo no la dejan ir.");
            }
            if (ChapterState.Jump >= 2)
            {
                Journal.Expect("peste_cenizal", Foci[3].at, 18f, "La peste en los campos",
                    "La peste llegó a los campos de Cenizal: hay infectados al norte de las casas y la Bruma se junta en el sembrado.");
                Journal.Expect("tomados_molino", new Vector3(74f, 0f, 46f), 16f, "El molino",
                    "Junto al molino hay Tomados que antes no estaban. Alguno tenía la ropa de la aldea.");
                Journal.Expect("bruma_rio", Foci[4].at, 12f, "El río",
                    "En la orilla del río, enfrente del campamento del médico, la Bruma ya no se va con el agua.");
            }
        }

        // ------------------------------------------------------------------------------------------ every half second, outside

        public static void Tick(Vector3 hero)
        {
            // laid again after a jump, and after the scene was loaded again (the statics outlive the scene)
            // and after a night of more (they grow)
            if (_fociJump != ChapterState.Jump || _fociNights != Growth || FociMissing()) LayFoci();
            if (Time.time >= _scanAt)
            {
                _scanAt = Time.time + 1f;
                ScanGroups(hero);
            }
            Remains(hero);
            if (Time.time >= _witherAt)
            {
                _witherAt = Time.time + 2f;
                Wither(hero);
            }
        }

        // ------------------------------------------------------------------------------------------ what grows in a focus
        // (2026-12-24) a focus read as a round stain on any ground: now the ground withers around it (BrumaCloud),
        // sick fungi, dead grass and crusted bones grow in it (Blender props set BrumaFoco) and the healthy plants of
        // the scatter inside it are taken away

        static float _witherAt;
        static readonly string[] Healthy = { "Helecho", "Pastizal", "Arbusto", "Hongos", "Flor" };

        static void DressFocus(Transform root, Focus fo, int index)
        {
            var rng = new System.Random(1000 + index * 37);
            int n = Mathf.RoundToInt(fo.radius * 2.4f);
            for (int k = 0; k < n; k++)
            {
                string id = k == 0 ? "HuesosFoco" : k % 3 == 1 ? "HongosFoco" : "PastoFoco";
                var prefab = Resources.Load<GameObject>("Props/" + id);
                float a = (float)rng.NextDouble() * Mathf.PI * 2f;
                float d = Mathf.Sqrt((float)rng.NextDouble()) * fo.radius * (id == "HongosFoco" ? 1.1f : 0.95f);
                float yaw = (float)rng.NextDouble() * 360f, s = 0.8f + 0.45f * (float)rng.NextDouble();
                if (prefab == null) continue;
                Vector3 p = fo.at + new Vector3(Mathf.Cos(a) * d, 0f, Mathf.Sin(a) * d);
                if (MapGrid.Loaded && MapGrid.BlockedAt(p.x, p.z)) continue;
                var g = Object.Instantiate(prefab, p, Quaternion.Euler(0f, yaw, 0f), root);
                g.name = id;
                g.transform.localScale = Vector3.one * s;
            }
        }

        static void Wither(Vector3 hero)
        {
            bool near = false;
            for (int i = 0; i < _foci.Length; i++)
                if (_foci[i] != null && Flat(_foci[i].transform.position, hero) < 50f) near = true;
            if (!near) return;
            foreach (var p in Object.FindObjectsByType<WorldProp>(FindObjectsSortMode.None))
            {
                if (p == null) continue;
                string n = p.name;
                bool healthy = false;
                foreach (var h in Healthy) if (n.StartsWith(h) && !n.StartsWith("HongosFoco")) { healthy = true; break; }
                if (!healthy) continue;
                for (int i = 0; i < _foci.Length; i++)
                    if (_foci[i] != null && Flat(p.transform.position, _foci[i].transform.position) < RadiusOf(Foci[i]) * 1.05f)
                    {
                        p.gameObject.SetActive(false);
                        break;
                    }
            }
        }

        // The groups of the markers with a phase: near the hero once their jump has happened, gone when he is far.
        static void ScanGroups(Vector3 hero)
        {
            var f = MapGrid.File;
            var w = MapWorld.Current;
            if (f == null || f.markers == null || w == null) return;
            foreach (var m in f.markers)
            {
                if (m == null || m.phase <= 0 || MapWorld.EnemyKey(m.type) == null) continue;
                GameObject root;
                _groups.TryGetValue(m.id, out root);
                bool due = ChapterState.Jump >= m.phase && !Missables.Spared(m.id);
                float d = Flat(hero, new Vector3(m.x, 0f, m.z));
                if (due && root == null && d < 70f)
                {
                    _groups[m.id] = w.SpawnPhaseGroup(m);
                }
                else if (root != null && (!due || d > 100f) && !Near(root, hero, 45f))
                {
                    Object.Destroy(root);
                    _groups.Remove(m.id);
                }
            }
        }

        // one of the group is still close to the hero (chasing him): the group stays
        static bool Near(GameObject root, Vector3 hero, float range)
        {
            foreach (Transform t in root.transform)
                if (t != null && Flat(t.position, hero) < range) return true;
            return false;
        }

        // every night he sleeps once there are no more jumps to come, the Bruma takes a little more ground
        static int Growth { get { return Mathf.Min(ChapterState.ExtraNights, ChapterState.MaxExtraNights); } }
        static float RadiusOf(Focus fo) { return fo.radius + 0.4f * Growth; }

        static bool FociMissing()
        {
            for (int i = 0; i < Foci.Length; i++)
                if (ChapterState.Jump >= Foci[i].jump && _foci[i] == null) return true;
            return false;
        }

        // The patches of Bruma of this jump and the ones before (a little thicker with each jump that passes).
        static void LayFoci()
        {
            var w = MapWorld.Current;
            if (w == null) return;
            var mat = w.BrumaCloudMaterial;
            int jump = ChapterState.Jump;
            for (int i = 0; i < Foci.Length; i++)
            {
                if (_foci[i] != null) { Object.Destroy(_foci[i]); _foci[i] = null; }
                var fo = Foci[i];
                if (jump < fo.jump) continue;
                float density = Mathf.Clamp01(fo.density + 0.1f * (jump - fo.jump) + 0.05f * Growth);
                fo.radius = RadiusOf(fo);
                var go = new GameObject(fo.name);
                go.transform.SetParent(w.transform, false);
                go.transform.position = fo.at;
                var area = go.AddComponent<BrumaArea>();
                area.Configure(fo.name, fo.radius, density);
                var cloud = go.AddComponent<BrumaCloud>();
                cloud.Begin(area, 1e7f, mat, fo.radius, density);
                cloud.AddFocusGround(31 * i + 7);
                DressFocus(go.transform, fo, i);
                _foci[i] = go;
            }
            _fociJump = jump;
            _fociNights = Growth;
        }

        // ------------------------------------------------------------------------------------------ the Rey Sapo's remains

        /// <summary>Called by Corpse when the boss falls: its body is searched, and where it lies is remembered.</summary>
        public static void OnBossDied(GameObject boss)
        {
            if (boss == null) return;
            AddRemainsSearch(boss);
            foreach (var f in new List<string>(ChapterState.AllFlags))
                if (f.StartsWith(RestosPrefix)) ChapterState.Unset(f);
            Vector3 p = boss.transform.position;
            float yaw = boss.transform.eulerAngles.y;
            ChapterState.Set(RestosPrefix + F(p.x) + ":" + F(p.z) + ":" + F(yaw));
            Journal.Write("rey_sapo_restos", "Los restos",
                "El Rey Sapo quedó tirado donde cayó, con la corona al lado. Lo que tiene adentro podría servir: la curandera sabría qué hacer con su glándula, y su cuero es más duro que cualquier armadura que vi.");
        }

        static string F(float v) { return v.ToString("0.00", CultureInfo.InvariantCulture); }

        static void AddRemainsSearch(GameObject go)
        {
            var s = go.GetComponent<Searchable>();
            if (s == null) s = go.AddComponent<Searchable>();
            s.table = "reysapo";
            s.displayName = "Rey Sapo";
            s.what = "los restos";
            s.radius = 2.8f;
            s.keyOverride = "rey_sapo";
        }

        // After loading, the body of the fight is gone: the same one is laid down where it fell.
        static void Remains(Vector3 hero)
        {
            if (_remains != null) return;
            if (!WorldState.Killed.Contains(BossName)) return;
            string rec = null;
            foreach (var f in ChapterState.AllFlags) if (f.StartsWith(RestosPrefix)) rec = f;
            if (rec == null) return;
            var parts = rec.Substring(RestosPrefix.Length).Split(':');
            float x, z, yaw;
            if (parts.Length < 3
                || !float.TryParse(parts[0], NumberStyles.Float, CultureInfo.InvariantCulture, out x)
                || !float.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out z)
                || !float.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out yaw)) return;
            var at = new Vector3(x, 0f, z);
            if (Flat(at, hero) > 70f) return;
            // the body of the fight is still there (same session)
            var live = GameObject.Find(BossName);
            if (live != null) { _remains = live; return; }
            _remains = StillSprite.Spawn("ReySapo", "death", at, yaw, "Restos del Rey Sapo");
            if (_remains != null) AddRemainsSearch(_remains);
        }

        // ------------------------------------------------------------------------------------------ the healer and the gland

        /// <summary>Extra answer for the healer's talk (Chapter1Talk.CuranderaChoices).</summary>
        public static void CuranderaChoices(DialogueNode n)
        {
            if (!HasItem(GlandItem)) return;
            n.Choice("Te traigo la glándula del Rey Sapo", CuranderaGland, GiveGland, ElixirFits, "no te entran dos frascos en el morral");
        }

        static bool ElixirFits()
        {
            var inv = Bag();
            var elixir = Merchants.Item(ElixirItem);
            return inv != null && elixir != null && inv.Room(elixir) >= 2;
        }

        static void GiveGland()
        {
            var inv = Bag();
            var elixir = Merchants.Item(ElixirItem);
            BrumaPx.Data.ItemDef used;
            if (inv == null || elixir == null || !inv.TakeOne(i => i != null && i.Id == GlandItem, out used)) return;
            inv.Add(elixir, 2);
            ChapterState.Set(GlandulaDada);
            Journal.Write("elixir_bilis", "Elixir de bilis",
                "La curandera exprimió la glándula del Rey Sapo, la hirvió con raíz amarga y la coló tres veces. Me dio dos frascos: bajan la Bruma de todo el cuerpo. No hay que malgastarlos.");
        }

        static DialogueNode CuranderaGland()
        {
            return new DialogueNode(
                "[tenso] ¿La glándula del Rey Sapo? ¿Lo mataste tú? Pensé que no lo iba a ver muerto nunca.",
                "[neutral] Esto se exprime, se hierve con raíz amarga y se cuela tres veces. Espera.",
                "[amable] Toma: dos frascos. Bebe uno cuando sientas la Bruma en los huesos, no antes.");
        }

        /// <summary>He carries the hide of the Rey Sapo.</summary>
        public static bool HasHide { get { return HasItem(HideItem); } }

        static bool HasItem(string id)
        {
            var inv = Bag();
            return inv != null && inv.CountWhere(i => i != null && i.Id == id) > 0;
        }

        static Inventory Bag()
        {
            var h = DioramaHeroCache.Hero;
            return h != null ? h.GetComponent<Inventory>() : null;
        }

        // ------------------------------------------------------------------------------------------ the summary

        /// <summary>One line per NPC for the end of the chapter, from what the world remembers.</summary>
        public static List<string> Summary()
        {
            var lines = new List<string>();
            int jump = ChapterState.Jump;

            // the coachman
            if (Has(NpcFate.FlagCocheroVendado)) lines.Add(jump >= 1 ? "El cochero llegó a Cenizal." : "Vendaste al cochero junto al poste.");
            else if (jump >= 1) lines.Add(WorldState.Killed.Contains("Tomado k20") ? "El cochero volvió como Tomado y lo mataste." : "El cochero volvió como Tomado.");
            else lines.Add("El cochero se quedó esperando junto al poste.");

            // the boy of the tower
            if (Has("superviviente_ayudado")) lines.Add("El muchacho de la torre sobrevivió.");
            else if (jump >= 1) lines.Add(WorldState.Killed.Contains("Tomado k22") ? "El muchacho de la torre volvió como Tomado y lo mataste." : "El muchacho de la torre volvió como Tomado.");
            else lines.Add("El muchacho de la torre se quedó solo y herido.");

            // the woodcutter
            if (Has(Stage4.LenadorVivo)) lines.Add("El leñador quedó libre y llegó a Cenizal.");
            else if (Has(Stage4.LenadorMuerto)) lines.Add("El leñador murió libre, a la orilla del río.");
            else if (Has(Stage4.LenadorLibre)) lines.Add("El leñador quedó libre.");
            else if (Has(NpcFate.FlagLenadorEncontrado)) lines.Add("El leñador sigue encadenado en el sótano.");
            else lines.Add("Alguien sigue encadenado bajo una cabaña del bosque.");

            Missables.SummaryLines(lines);

            // the doctor
            if (Has(Stage4.MedicoHuyo)) lines.Add("El médico de la peste huyó.");
            else if (Has(Chapter1Talk.FlagSospecha)) lines.Add("El médico de la peste sigue junto al río, vigilando.");
            else lines.Add("El médico de la peste sigue junto al río.");
            Stage6.SummaryLines(lines);

            // the Rey Sapo
            if (WorldState.Killed.Contains(BossName)) lines.Add(HasItem(HideItem) ? "El Rey Sapo está muerto. Llevas su cuero." : "El Rey Sapo está muerto.");
            else lines.Add("El Rey Sapo sigue en su cueva.");

            if (Has(GlandulaDada)) lines.Add("La curandera hizo un remedio con su glándula.");
            if (Has(Stage4.Marcado)) lines.Add("En Cenizal te recuerdan por la cruz de ceniza.");
            return lines;
        }
    }
}
