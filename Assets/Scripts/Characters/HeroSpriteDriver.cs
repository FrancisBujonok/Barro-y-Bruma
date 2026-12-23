using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.Data;
using BrumaPx.Player;
using UnityEngine;
using UnityEngine.InputSystem;

namespace BrumaPx.Characters
{
    /// <summary>
    /// Makes the hero a layered sprite. It reads what already exists (Equipment for the four armour slots, HeroBody
    /// for wounds and Bruma, DioramaHero and HeroCombat for what he is doing) plus the Armament for weapon and
    /// shield, and tells a DioramaSprite what to wear, where to look and which clip to play.
    /// It installs itself on the object called "Hero" when Resources/HeroSpriteConfig says so; no scene is edited.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class HeroSpriteDriver : MonoBehaviour
    {
        HeroSpriteConfig _config;
        DioramaSprite _sprite;
        DioramaHero _hero;
        HeroCombat _combat;
        HeroBody _body;
        Health _health;
        Equipment _equipment;
        Armament _armament;
        int[] _zoneBodyIndex;
        int _testWeapon;
        bool _wasSheathed;
        readonly List<CharacterLayerSet.Layer> _layers = new List<CharacterLayerSet.Layer>();

        // Layered Blender hero: one stacked sheet per clip for what he wears, made when first needed.
        HeroLayerStack _stack;
        string _gearKey;
        Coroutine _warm;
        readonly List<string> _items = new List<string>();
        readonly List<string> _wanted = new List<string>();
        readonly List<string> _wearing = new List<string>();
        readonly Dictionary<string, HeroLayerStack.Result> _stacked = new Dictionary<string, HeroLayerStack.Result>();
        readonly List<HeroLayerStack.Result> _retired = new List<HeroLayerStack.Result>();   // previous gear, still on screen
        readonly HashSet<int> _noLayers = new HashSet<int>();
        bool _sheetsHero;                       // the Blender hero: one sheet per clip, stacked from the layers
        // Weapon family: "" the sword's clips, "_h" the axe's (two hands), "_e" sword and shield. A clip of the
        // family replaces the sword's clip of the same name; the clips a family has no own version of are shared.
        string _family = string.Empty;
        readonly Dictionary<string, string> _reverseOf = new Dictionary<string, string>();   // draw_h -> sheathe_h
        CharacterLayerSet _runtimeSet;

        // AfterSceneLoad only runs for the first scene of the session (the menu in a real game): every scene loaded
        // later (the chapter, after "Nueva partida" or "Continuar") is caught by sceneLoaded.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            UnityEngine.SceneManagement.SceneManager.sceneLoaded -= OnSceneLoaded;
            UnityEngine.SceneManagement.SceneManager.sceneLoaded += OnSceneLoaded;
            Attach();
        }

        static void OnSceneLoaded(UnityEngine.SceneManagement.Scene scene, UnityEngine.SceneManagement.LoadSceneMode mode)
        {
            Attach();
        }

        static void Attach()
        {
            var config = Resources.Load<HeroSpriteConfig>(HeroSpriteConfig.ResourcePath);
            if (config == null || !config.useSprite || config.Active == null || config.material == null) return;
            var hero = Object.FindFirstObjectByType<DioramaHero>();
            if (hero == null || hero.GetComponent<HeroSpriteDriver>() != null) return;
            hero.gameObject.AddComponent<HeroSpriteDriver>()._config = config;
        }

        void Start()
        {
            if (_config == null) { enabled = false; return; }
            _hero = GetComponent<DioramaHero>();
            _combat = GetComponent<HeroCombat>();
            _body = GetComponent<HeroBody>();
            _health = GetComponent<Health>();
            _equipment = GetComponent<Equipment>();
            _armament = GetComponent<Armament>();
            if (_armament == null) _armament = gameObject.AddComponent<Armament>();
            if (_armament.Weapon == null) _armament.SetWeapon(_config.weapon);
            if (_armament.Shield == null) _armament.SetShield(_config.shield);

            // The old look stays in place (other scripts move those transforms); it just stops being drawn.
            foreach (var r in GetComponentsInChildren<MeshRenderer>(true)) r.enabled = false;

            // The Blender hero has no pictures of its own: every clip is stacked from Resources/<layerFolder>.
            // Without those files (or with layeredHero off) it falls back to the LPC hero and says so.
            var set = _config.Active;
            if (set.layered)
            {
                if (_config.layeredHero) _stack = HeroLayerStack.Load(_config.layerFolder);
                if (_stack == null)
                {
                    Debug.LogError("Héroe por capas: no se encontró Resources/" + _config.layerFolder +
                                   "/_meta.json (o layeredHero está apagado). El héroe de Blender solo existe por " +
                                   "capas; se usa el héroe LPC.");
                    set = _config.layers;
                    if (set == null) { enabled = false; return; }
                }
            }

            var go = new GameObject("Sprite");
            go.transform.SetParent(transform, false);
            _sprite = go.AddComponent<DioramaSprite>();
            _sprite.set = set;
            _sprite.material = _config.material;
            _sprite.shadowMaterial = _config.shadowMaterial;

            var ids = set.zoneIds;
            _zoneBodyIndex = new int[ids.Length];
            for (int i = 0; i < ids.Length; i++) _zoneBodyIndex[i] = _body != null ? _body.IndexOf(ids[i]) : -1;

            if (set.layered || set.ClipsHaveSheets)
            {
                _sheetsHero = true;
                _sprite.UseClipSheets();
                if (_stack == null && _config.layeredHero) _stack = HeroLayerStack.Load(_config.layerFolder);
                if (_stack != null)
                {
                    _sprite.set = _runtimeSet = WithLayerClips(set);
                    _sprite.clipSheetMissing = StackClip;
                }
            }
            if (_equipment != null) _equipment.Changed += Rebuild;
            _armament.Changed += Rebuild;
            if (_health != null) _health.Damaged += OnDamaged;
            Rebuild();
        }

        void OnDestroy()
        {
            if (_equipment != null) _equipment.Changed -= Rebuild;
            if (_armament != null) _armament.Changed -= Rebuild;
            if (_health != null) _health.Damaged -= OnDamaged;
            ForgetStacks();
            if (_runtimeSet != null) Destroy(_runtimeSet);
        }

        /// <summary>A copy of the set with the clips that only exist as layers (the axe's _h and the shield's _e
        /// ones, and their reversed draw_h / draw_e): frames, cell, feet and blow frames come from the files,
        /// speed and looping from the sword's clip of the same name.</summary>
        CharacterLayerSet WithLayerClips(CharacterLayerSet source)
        {
            var copy = ScriptableObject.Instantiate(source);
            copy.name = source.name + " (capas)";
            foreach (string name in _stack.ClipNames)
            {
                if (copy.ClipIndex(name) >= 0) continue;
                string baseName = BaseOf(name);
                int b = copy.ClipIndex(baseName);
                if (b < 0) continue;
                var clip = LayerClip(name, copy.clips[b]);
                if (clip != null) copy.clips.Add(clip);
            }
            // reversed clips (draw = sheathe backwards): one per family that has its own sheathe
            int count = copy.clips.Count;
            for (int i = 0; i < count; i++)
            {
                var r = copy.clips[i];
                if (!r.reverse) continue;
                string src = ReverseSource(copy, r);
                if (src == null) continue;
                foreach (string fam in Families)
                {
                    if (copy.ClipIndex(r.name + fam) >= 0 || !_stack.HasClip(src + fam)) continue;
                    var clip = LayerClip(src + fam, r);
                    if (clip == null) continue;
                    clip.name = r.name + fam;
                    clip.reverse = true;
                    copy.clips.Add(clip);
                    _reverseOf[clip.name] = src + fam;
                }
            }
            return copy;
        }

        static readonly string[] Families = { "_h", "_e" };

        /// <summary>The clip a reversed clip plays backwards: the one it names, or (older sets) the one that shares
        /// its sheet.</summary>
        static string ReverseSource(CharacterLayerSet set, CharacterLayerSet.Clip clip)
        {
            if (!clip.reverse) return null;
            if (!string.IsNullOrEmpty(clip.reverseOf)) return clip.reverseOf;
            if (clip.sheet == null) return null;
            foreach (var other in set.clips)
                if (!other.reverse && other.sheet == clip.sheet) return other.name;
            return null;
        }

        static string BaseOf(string name)
        {
            foreach (string fam in Families)
                if (name.EndsWith(fam, System.StringComparison.Ordinal)) return name.Substring(0, name.Length - fam.Length);
            return name;
        }

        static string FamilyOf(string name)
        {
            foreach (string fam in Families)
                if (name.EndsWith(fam, System.StringComparison.Ordinal)) return fam;
            return string.Empty;
        }

        CharacterLayerSet.Clip LayerClip(string name, CharacterLayerSet.Clip like)
        {
            int frames, hitFrom, hitTo;
            Vector2Int size;
            Vector2 feet;
            if (!_stack.ClipInfo(name, out frames, out size, out feet, out hitFrom, out hitTo)) return null;
            return new CharacterLayerSet.Clip
            {
                name = name, frames = frames, directions = like.directions, fps = like.fps, loop = like.loop,
                size = size, feet = feet, hitFrom = hitFrom, hitTo = hitTo,
            };
        }

        /// <summary>The clip to play for a sword clip name with what he holds now: the family's own one when it
        /// exists, otherwise the shared one.</summary>
        string Pick(string clip)
        {
            if (_family.Length == 0) return clip;
            string v = clip + _family;
            return _sprite.HasClip(v) ? v : clip;
        }

        /// <summary>Whether a clip of the set can be shown with the weapon family in hand (the warm-up skips the
        /// rest: with the axe, the sword's idle and the shield's clips are never stacked).</summary>
        bool Relevant(string clip)
        {
            string fam = FamilyOf(clip);
            if (fam.Length > 0) return fam == _family;
            return _family.Length == 0 || !_sprite.HasClip(clip + _family);
        }

        string FamilyFor()
        {
            var w = _armament != null ? _armament.Weapon : null;
            if (w != null && w.Class == WeaponClass.Pesada) return "_h";
            if (_armament != null && _armament.Shield != null) return "_e";
            return string.Empty;
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (_sprite != null && amount > 0f) _sprite.Flash();
        }

        /// <summary>Works out the stack of layers from what is worn and held.</summary>
        void Rebuild()
        {
            if (_sprite == null) return;
            var set = _sprite.set;
            if (_sheetsHero)                   // the Blender hero: layers stacked per clip
            {
                if (_stack != null) RebuildStacks();
                return;
            }
            _layers.Clear();

            bool headgear = _equipment != null && _equipment.Worn(ArmorSlot.Cabeza) != null;
            for (int i = 0; i < set.baseLayers.Length; i++)
            {
                string id = set.baseLayers[i];
                if (headgear && System.Array.IndexOf(set.hiddenUnderHeadgear, id) >= 0) continue;
                var l = set.Find(id);
                if (l != null && l.sheet != null) _layers.Add(l);
            }
            if (_equipment != null)
                for (int s = 0; s < ArmorSlotInfo.Count; s++)
                {
                    ArmorDef piece = _equipment.Worn((ArmorSlot)s);
                    if (piece != null) set.CollectFor(piece.Id, _layers);
                }
            if (_armament.Weapon != null) set.CollectFor(_armament.Weapon.Id, _layers);
            if (_armament.Shield != null) set.CollectFor(_armament.Shield.Id, _layers);
            _sprite.SetLayers(_layers);
        }

        // ---- layered Blender hero -------------------------------------------------------------------------

        /// <summary>What is worn changed: works out the layers and, if they are new, drops the old sheets.</summary>
        void RebuildStacks()
        {
            _items.Clear();
            if (_armament.Weapon != null) _items.Add(_armament.Weapon.Id);
            if (_armament.Shield != null) _items.Add(_armament.Shield.Id);
            if (_equipment != null)
                for (int s = 0; s < ArmorSlotInfo.Count; s++)
                {
                    ArmorDef piece = _equipment.Worn((ArmorSlot)s);
                    if (piece != null) _items.Add(piece.Id);
                }
            _stack.LayersFor(_items, _wanted);
            _family = FamilyFor();
            string key = _family + "#" + string.Join("|", _wanted);
            if (key == _gearKey) return;
            // The sheets of the old gear stay on screen until the new ones replace them, clip by clip.
            if (_warm != null) { StopCoroutine(_warm); _warm = null; }
            _retired.AddRange(_stacked.Values);
            _stacked.Clear();
            _noLayers.Clear();
            _gearKey = key;
            _wearing.Clear();
            _wearing.AddRange(_wanted);
            _warm = StartCoroutine(WarmUp());
        }

        // Stacks the other clips in the background: the files are read here, the vote runs on a worker thread
        // (it is most of the work) and the textures are made back here, so changing gear never stalls the game.
        System.Collections.IEnumerator WarmUp()
        {
            var clips = _sprite.set.clips;
            int first = Mathf.Max(0, _sprite.ClipIndexOf(_sprite.ClipName));   // the clip on screen goes first
            var done = new bool[clips.Count];
            for (int n = 0; n < clips.Count; n++)
            {
                int i = (first + n) % clips.Count;
                if (n > 0) yield return null;
                if (done[i] || _noLayers.Contains(i)) continue;
                done[i] = true;
                if (!Relevant(clips[i].name)) continue;
                string source = SourceOf(clips[i]);
                if (source == null) { _noLayers.Add(i); continue; }
                if (!_stacked.ContainsKey(source))
                {
                    var job = _stack.Begin(source, _wearing);
                    if (job == null) { Accept(i, source, null); continue; }
                    var load = _stack.LoadAsync(job);           // one file per frame, loaded asynchronously
                    while (load.MoveNext()) yield return load.Current;
                    if (!job.Loaded) { Accept(i, source, null); continue; }
                    var task = System.Threading.Tasks.Task.Run(() => HeroLayerStack.Vote(job));
                    while (!task.IsCompleted) yield return null;
                    if (task.IsFaulted) Debug.LogException(task.Exception);
                    if (_stacked.ContainsKey(source)) { Accept(i, source, _stacked[source]); continue; }   // made meanwhile
                    Accept(i, source, task.IsFaulted ? null : HeroLayerStack.Finish(job));
                }
                else Accept(i, source, _stacked[source]);
            }
            // Every clip now shows the new gear: the old sheets can go.
            foreach (var r in _retired) r.Destroy();
            _retired.Clear();
            _warm = null;
        }

        /// <summary>The sprite is about to draw a clip with no stacked sheet. A clip with nothing else to show (every
        /// clip of the Blender hero) is stacked at once; one with a whole sheet keeps it until the warm-up gets there.</summary>
        void StackClip(int index)
        {
            if (_stack == null || _gearKey == null || _noLayers.Contains(index)) return;
            if (_sprite.set.clips[index].sheet != null) return;
            string source = SourceOf(_sprite.set.clips[index]);
            if (source == null) { _noLayers.Add(index); return; }
            HeroLayerStack.Result r;
            if (!_stacked.TryGetValue(source, out r)) r = _stack.Compose(source, _wearing);
            Accept(index, source, r);
        }

        // Checks a stacked sheet against the clip and hands it to the sprite.
        void Accept(int index, string source, HeroLayerStack.Result r)
        {
            var clip = _sprite.set.clips[index];
            if (r == null || r.sheet == null || r.sheet.width != r.size.x * clip.frames ||
                r.sheet.height != r.size.y * Mathf.Max(1, clip.directions))
            {
                Debug.LogWarning("Héroe por capas: no se pudo armar '" + source + "'" +
                                 (clip.sheet != null ? "; queda la hoja entera." : "; esa animación no se va a ver."));
                if (r != null && !_stacked.ContainsValue(r)) r.Destroy();
                _noLayers.Add(index);
                _sprite.ClearClipSheet(index);    // never leave it on a sheet of the old gear
                return;
            }
            _stacked[source] = r;
            _sprite.SetClipSheet(index, r.sheet, r.zones, r.size, r.feet);
        }

        // The layered clip a clip draws from: its own name, or for a reversed clip (draw) the clip with its sheet.
        string SourceOf(CharacterLayerSet.Clip clip)
        {
            if (_stack.HasClip(clip.name)) return clip.name;
            string src;
            if (_reverseOf.TryGetValue(clip.name, out src)) return src;
            src = ReverseSource(_sprite.set, clip);
            return src != null && _stack.HasClip(src) ? src : null;
        }

        void ForgetStacks()
        {
            if (_warm != null) { StopCoroutine(_warm); _warm = null; }
            if (_sprite != null) _sprite.ClearClipSheets();
            foreach (var r in _stacked.Values) r.Destroy();
            _stacked.Clear();
            foreach (var r in _retired) r.Destroy();
            _retired.Clear();
            _noLayers.Clear();
            _gearKey = null;
        }

        void Update()
        {
            if (_sprite == null) return;
            if (_config.testKeys) TestKeys();
            Face();
            Animate();
            Zones();
        }

        // The hero turns in steps of 45 degrees in the world. The Blender sheets have one view per step; the LPC
        // sheets have four, and diagonals use the side view.
        void Face()
        {
            float camYaw = _hero != null && _hero.sceneCamera != null ? _hero.sceneCamera.transform.eulerAngles.y : 45f;
            _sprite.direction = CharacterLayerSet.ViewFor(transform.eulerAngles.y - camYaw, _sprite.set.views);
        }

        // Picks the clip from what HeroCombat and DioramaHero are doing. Timed actions (attacks, roll, hurt,
        // sheathing) hold the frame that matches their own clock, so the picture never runs ahead of the hit.
        void Animate()
        {
            bool dead = _health != null && _health.IsDead;
            if (dead)
            {
                _sprite.Play(_sprite.HasClip("death") ? Pick("death") : Pick("hurt"), 1f, false);
                return;
            }
            if (_combat == null)
            {
                _sprite.Play(_hero != null && _hero.IsMoving ? "walk" : "idle", 1f, false);
                return;
            }

            bool sheathed = _combat.Sheathed;
            string s = sheathed && _sprite.HasClip("idle_s") ? "_s" : string.Empty;
            bool dodging = _combat.IsDodging;

            if (_combat.IsSheathing && _sprite.HasClip("sheathe"))
            {
                string clip = _combat.SheathingIn || !_sprite.HasClip("draw") ? "sheathe" : "draw";
                Hold(Pick(clip), _combat.SheathProgress);
            }
            else if (_combat.IsHurt && _sprite.HasClip("hurt" + s))
                Hold(Pick("hurt" + s), _combat.HurtProgress);
            else if (dodging && _sprite.HasClip("roll" + s))
                HoldTimed(Pick("roll" + s), _combat.DodgeProgress, RollTiming);   // the whole roll, getting up included
            else if (_combat.IsAttacking)
            {
                string clip = (_combat.IsHeavyAttack ? "heavy" : "light") + (_combat.ComboStep + 1);
                if (!_sprite.HasClip(clip)) clip = _sprite.HasClip("slash") ? "slash" : "light1";
                clip = Pick(clip);
                var c = _sprite.set.clips[_sprite.set.ClipIndex(clip)];
                int to = c.hitTo > c.hitFrom ? c.hitTo : c.frames;
                _sprite.Hold(clip, _combat.AttackFrame(c.frames, c.hitFrom, to));
            }
            else if (_combat.IsParrying && _sprite.HasClip("parry"))
                Hold(Pick("parry"), _combat.ParryProgress);
            else if (_combat.IsBlockHit && _combat.IsGuarding && _sprite.HasClip("block"))
                Hold(Pick("block"), _combat.BlockProgress);
            else if (_combat.IsGuarding && _sprite.HasClip("guard"))
            {
                if (_hero != null && _hero.IsMoving && _sprite.HasClip("guard_walk")) _sprite.Play(Pick("guard_walk"), 1f, false);
                else Hold(Pick("guard"), _combat.GuardRaise);
            }
            else if (_hero != null && _hero.IsMoving)
            {
                bool run = _hero.IsRunning && _sprite.HasClip("sprint" + s);
                // a slower sprint (weapon in hand) plays its steps slower too, so the feet do not slide
                _sprite.Play(Pick(run ? "sprint" + s : (_sprite.HasClip("walk" + s) ? "walk" + s : "walk")),
                             run ? _hero.RunFactor : (_hero.IsRunning ? _config.runSpeed : 1f), false);
            }
            else _sprite.Play(Pick(_sprite.HasClip("idle" + s) ? "idle" + s : "idle"), 1f, sheathed != _wasSheathed);
            _wasSheathed = sheathed;
        }

        // Share of the dodge time each frame of the 10-frame roll gets (tools/blender/hero_clips.py roll()):
        // load, dive, shoulder, two tucked turns, legs opening, squashed landing, skid, rise, settle. Souls-like
        // pacing: with the 0.8 s roll every frame of the turn stays on screen about 80 ms (about 12 fps), so the
        // tumble reads; the landing and getting up are held a little longer, which gives the roll its weight.
        static readonly float[] RollTiming = { 0.8f, 0.85f, 0.95f, 1.0f, 1.0f, 0.9f, 1.1f, 1.0f, 0.95f, 1.05f };

        /// <summary>Like Hold, but each frame lasts its own share of the action (weights, any scale).</summary>
        void HoldTimed(string clip, float progress, float[] weights)
        {
            int n = _sprite.FramesOf(clip);
            if (weights == null || weights.Length != n) { Hold(clip, progress); return; }
            float total = 0f;
            for (int i = 0; i < n; i++) total += weights[i];
            float at = Mathf.Clamp01(progress) * total, sum = 0f;
            for (int i = 0; i < n; i++)
            {
                sum += weights[i];
                if (at < sum) { _sprite.Hold(clip, i); return; }
            }
            _sprite.Hold(clip, n - 1);
        }

        void Hold(string clip, float progress)
        {
            int n = _sprite.FramesOf(clip);
            _sprite.Hold(clip, Mathf.Min(n - 1, Mathf.FloorToInt(progress * n)));
        }

        void Zones()
        {
            if (_body == null || _zoneBodyIndex == null || _body.Count == 0) return;
            for (int i = 0; i < _zoneBodyIndex.Length; i++)
            {
                int b = _zoneBodyIndex[i];
                if (b < 0) continue;
                _sprite.SetZone(i + 1, (int)_body.Wound(b), _body.Level(b) / 100f);
            }
        }

        void TestKeys()
        {
            var kb = Keyboard.current;
            if (kb == null) return;
            if (kb.f9Key.wasPressedThisFrame && _config.testWeapons.Length > 0)
            {
                _testWeapon = (_testWeapon + 1) % (_config.testWeapons.Length + 1);
                _armament.SetWeapon(_testWeapon == 0 ? null : _config.testWeapons[_testWeapon - 1]);
            }
            if (kb.f10Key.wasPressedThisFrame)
                _armament.SetShield(_armament.Shield == null ? _config.testShield : null);
        }
    }
}
