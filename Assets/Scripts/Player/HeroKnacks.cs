using System.Collections.Generic;
using BrumaPx.Combat;
using BrumaPx.World;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>
    /// The knacks of the fox that take standing still or a key (HeroSkills has the numbers of the others):
    /// - "Hacerse el muerto": still for a moment next to a body, the infected take him for another one (EnemyBrain asks).
    /// - "Oreja en tierra": still for a moment, he feels the steps of whoever walks around (PixelHud draws them).
    /// - "Soplar la vela": the interact key puts out a lantern or a candle (BlownLamps).
    /// HeroProgress adds it to the hero.
    /// </summary>
    [DefaultExecutionOrder(450)]             // after the prompts of the world: a flame is the last thing to offer
    [DisallowMultipleComponent]
    public sealed class HeroKnacks : MonoBehaviour
    {
        const float StillToLie = 0.6f, StillToListen = 0.8f;
        const float BodyReach = 1.9f, EarReach = 24f, Stride = 0.75f;
        /// <summary>Seconds a step stays drawn, and seconds its ring takes to open.</summary>
        public const float FootfallLife = 3.6f, FootfallRing = 0.9f;

        public struct Footfall
        {
            public Vector3 pos, dir;
            public float at;
        }

        /// <summary>The steps he feels, oldest first.</summary>
        public static readonly List<Footfall> Footfalls = new List<Footfall>();
        /// <summary>He lies low next to a body: the infected that have not seen him do not notice him.</summary>
        public static bool PlayingDead { get; private set; }
        /// <summary>He is still enough to feel the ground.</summary>
        public static bool Listening { get; private set; }

        sealed class Walker { public Vector3 last; public float dist; public int seen; public bool left; }
        readonly Dictionary<EnemyBrain, Walker> _walkers = new Dictionary<EnemyBrain, Walker>();
        readonly List<EnemyBrain> _gone = new List<EnemyBrain>();

        DioramaHero _hero;
        HeroCombat _combat;
        Health _health;
        BrumaPx.Atmosphere.DayNightWeather _sky;
        Vector3 _last;
        float _still, _keep;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            Footfalls.Clear();
            PlayingDead = Listening = false;
        }

        void Start()
        {
            _hero = GetComponent<DioramaHero>();
            _combat = GetComponent<HeroCombat>();
            _health = GetComponent<Health>();
            _last = transform.position;
        }

        void OnDisable()
        {
            Footfalls.Clear();
            PlayingDead = Listening = false;
        }

        void Update()
        {
            Vector3 p = transform.position;
            bool moved = (p - _last).sqrMagnitude > 1e-6f;
            _last = p;
            bool idle = !moved && _combat != null && _health != null && !_health.IsDead && !_combat.IsAttacking && !_combat.IsDodging
                        && !_combat.IsGuarding && !_combat.IsHurt;
            _still = idle ? _still + Time.deltaTime : 0f;

            PlayingDead = HeroSkills.Has(Skill.HacerseElMuerto) && _still >= StillToLie && NextToABody(p);
            Listening = HeroSkills.Has(Skill.OrejaEnTierra) && _still >= StillToListen && Underground.Current == null;
            FeelSteps(p);

            _keep -= Time.deltaTime;
            if (_keep <= 0f) { _keep = 0.3f; BlownLamps.Keep(); }
            if (HeroSkills.Has(Skill.SoplarLaVela)) OfferFlame(p);
        }

        // someone he killed, or one of the dead the map has lying around
        static bool NextToABody(Vector3 p)
        {
            for (int i = 0; i < Corpse.All.Count; i++)
                if (Corpse.All[i] != null && Close(Corpse.All[i].transform.position, p)) return true;
            for (int i = 0; i < BrumaSource.All.Count; i++)
                if (BrumaSource.All[i] != null && BrumaSource.All[i].IsBody && Close(BrumaSource.All[i].transform.position, p)) return true;
            return false;
        }

        static bool Close(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return (a - b).sqrMagnitude <= BodyReach * BodyReach;
        }

        void FeelSteps(Vector3 p)
        {
            float now = Time.time;
            while (Footfalls.Count > 0 && now - Footfalls[0].at > FootfallLife) Footfalls.RemoveAt(0);
            if (!Listening) { if (_walkers.Count > 0) _walkers.Clear(); return; }
            for (int i = 0; i < EnemyBrain.All.Count; i++)
            {
                var e = EnemyBrain.All[i];
                if (e == null || e.Dormant || !e.isActiveAndEnabled) continue;      // one that waits in hiding does not walk
                Vector3 q = e.transform.position, d = q - p;
                d.y = 0f;
                Walker w;
                if (d.sqrMagnitude > EarReach * EarReach) { _walkers.Remove(e); continue; }
                if (!_walkers.TryGetValue(e, out w)) { _walkers[e] = new Walker { last = q, dist = Stride * 0.5f, seen = Time.frameCount }; continue; }
                Vector3 step = q - w.last;
                step.y = 0f;
                w.last = q;
                w.seen = Time.frameCount;
                w.dist += step.magnitude;
                if (w.dist < Stride) continue;
                w.dist = 0f;
                w.left = !w.left;
                Vector3 fwd = step.normalized, side = new Vector3(fwd.z, 0f, -fwd.x) * (w.left ? -0.14f : 0.14f);
                Footfalls.Add(new Footfall { pos = new Vector3(q.x, 0f, q.z) + side, dir = fwd, at = now });
            }
            _gone.Clear();
            foreach (var kv in _walkers) if (kv.Key == null || kv.Value.seen != Time.frameCount) _gone.Add(kv.Key);
            for (int i = 0; i < _gone.Count; i++) _walkers.Remove(_gone[i]);
        }

        void OfferFlame(Vector3 p)
        {
            if (HeroTask.Busy || Inventory.MenuOpen || TimeJump.Running || MapLoot.PromptTaken || Refuge.At(p) != null) return;
            if (_hero == null || _hero.PromptNpc != null || (_hero.dialogue != null && _hero.dialogue.IsOpen) || !_combat.CanAct) return;
            if (_sky == null) _sky = FindFirstObjectByType<BrumaPx.Atmosphere.DayNightWeather>();
            if (_sky == null || _sky.LampStrength < 0.05f) return;           // by day they are not lit
            var flame = BlownLamps.Near(p);
            if (flame == null) return;
            MapLoot.SetPrompt("[Interactuar] Soplar la llama");
            if (DioramaInput.InteractPressed()) HeroTask.Begin("Soplas la llama", 0.45f, 0f, "sfx_soplo", () => BlownLamps.Blow(flame));
        }
    }
}
