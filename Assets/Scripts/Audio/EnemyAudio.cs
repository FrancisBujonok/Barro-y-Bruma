using System.Collections.Generic;
using BrumaPx.Combat;
using UnityEngine;

namespace BrumaPx.Audio
{
    /// <summary>
    /// The sounds of one enemy. AudioManager adds it to every EnemyBrain; it only watches the brain's state and the
    /// Health, so no enemy script calls it.
    /// - Alert when it starts chasing; a wind-up sound when it starts an attack and the blow (claw, bite, axe, bolt)
    ///   at the end of the wind-up (the crossbowman then cranks his bow back during the recovery); hurt; death. The impact of the hero's sword is HeroAudio's.
    /// - Now and then a voice (groan, growl, whisper) while the hero is near, so he can tell where they are.
    /// - Footsteps by distance walked, on the surface under it (the hound pads, the toad king splats, the ambusher
    ///   of the mist makes no sound at all).
    /// - The Tomado and the Rey Sapo carry a hum of Bruma; by day the Rey Sapo snores in his cave.
    /// The raider and the crossbowman are people: no voice (the game has none), only gear and weapons.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class EnemyAudio : MonoBehaviour
    {
        sealed class Kit
        {
            public string voz, alerta, ataque, golpe, dano, muerte, paso;
            public string recarga;          // after the blow, during the recovery (the crossbowman's ratchet)
            public float recargaAt = 0.25f; // seconds after the blow
            public float stride = 0.9f, stepVol = 0.28f, stepPitch = 1f, voiceVol = 0.7f, height = 1f;
            public bool aura, snore, boss;
        }

        static readonly Dictionary<string, Kit> Kits = new Dictionary<string, Kit>
        {
            { "Infectado", new Kit { voz = "en_infectado_voz", alerta = "en_infectado_alerta", ataque = "en_infectado_ataque", golpe = "en_garra",
                dano = "en_infectado_dano", muerte = "en_infectado_muerte", paso = "surface", stepPitch = 0.92f } },
            { "Hinchado", new Kit { voz = "en_hinchado_voz", alerta = "en_hinchado_alerta", ataque = "en_hinchado_ataque", golpe = "en_golpazo",
                dano = "en_hinchado_dano", muerte = "en_hinchado_muerte", paso = "surface", stride = 1.1f, stepVol = 0.42f, stepPitch = 0.72f } },
            { "Tomado", new Kit { voz = "en_tomado_voz", alerta = "en_tomado_alerta", ataque = "en_tomado_ataque", golpe = "en_garra",
                dano = "en_tomado_dano", muerte = "en_tomado_muerte", paso = "surface", stepPitch = 0.85f, aura = true } },
            { "Sabueso", new Kit { voz = "en_sabueso_voz", alerta = "en_sabueso_alerta", ataque = "en_sabueso_ataque", golpe = "en_mordida",
                dano = "en_sabueso_dano", muerte = "en_sabueso_muerte", paso = "en_patas", stride = 0.7f, stepVol = 0.35f, height = 0.5f } },
            { "Saqueador", new Kit { alerta = "en_desenvainar", golpe = "en_hacha", dano = "en_humano_dano", muerte = "en_humano_muerte",
                paso = "surface" } },
            { "Ballestero", new Kit { alerta = "en_desenvainar", ataque = "en_ballesta_apuntar", golpe = "en_ballesta_disparo",
                recarga = "en_ballesta_tensar", recargaAt = 0.3f, dano = "en_humano_dano",
                muerte = "en_humano_muerte", paso = "surface" } },
            { "Emboscador", new Kit { voz = "en_emboscador_voz", alerta = "en_emboscador_alerta", ataque = "en_emboscador_ataque", golpe = "en_tajo",
                dano = "en_emboscador_dano", muerte = "en_emboscador_muerte", voiceVol = 0.55f } },
            { "ReySapo", new Kit { voz = "en_sapo_voz", alerta = "en_sapo_despertar", ataque = "en_sapo_ataque", golpe = "en_sapo_mordida",
                dano = "en_sapo_dano", muerte = "en_sapo_muerte", paso = "en_sapo_paso", stride = 1.8f, stepVol = 0.85f, voiceVol = 1f,
                height = 1.6f, aura = true, snore = true, boss = true } },
        };

        // Several of the same kind (a pack of hounds) must not all bark in the same instant.
        static readonly Dictionary<string, float> LastByKey = new Dictionary<string, float>();

        const float HearRange = 40f;      // farther than this nothing is played or counted
        const float VoiceRange = 18f;
        const float StepRange = 15f;

        EnemyBrain _brain;
        Health _health;
        Kit _kit;
        EnemyBrain.State _last;
        bool _wasDormant;
        float _voiceTimer, _hurtUntil, _alertUntil, _lastWake = -999f;
        float _attackClock = -1f;
        float _reloadAt = -1f;
        float _walked;
        Vector3 _lastPos;
        AudioSource _aura, _snore;

        AudioManager Am { get { return AudioManager.Instance; } }
        Vector3 Mouth { get { return transform.position + Vector3.up * _kit.height; } }

        void Start()
        {
            _brain = GetComponent<EnemyBrain>();
            _health = GetComponent<Health>();
            if (_brain == null || _brain.profile == null || Am == null) { enabled = false; return; }
            if (!Kits.TryGetValue(_brain.profile.name, out _kit)) _kit = Kits["Infectado"];
            // counted as calm at first, so an enemy that is already on the hero when its sound starts still alerts
            _last = _brain.Current == EnemyBrain.State.Dead ? EnemyBrain.State.Dead : EnemyBrain.State.Idle;
            _wasDormant = _brain.Dormant;
            _lastPos = transform.position;
            _voiceTimer = Random.Range(2f, 8f);
            if (_health != null)
            {
                _health.Damaged += OnDamaged;
                _health.Died += OnDied;
            }
            if (_kit.aura) _aura = Loop("en_aura_bruma", 2f, 12f);
            if (_kit.snore) _snore = Loop("en_sapo_ronquido", 3f, 26f);
        }

        void OnDestroy()
        {
            if (_health == null) return;
            _health.Damaged -= OnDamaged;
            _health.Died -= OnDied;
        }

        AudioSource Loop(string key, float min, float max)
        {
            var s = Am.CreateLoop(key, AudioChannel.Efectos, transform, true);
            s.transform.localPosition = Vector3.up * _kit.height;
            s.minDistance = min;
            s.maxDistance = max;
            s.rolloffMode = AudioRolloffMode.Linear;
            if (s.clip != null) { s.Play(); s.time = Random.Range(0f, s.clip.length * 0.9f); }
            return s;
        }

        float Dist { get { return Vector3.Distance(transform.position, Am.ListenerPosition); } }

        bool Say(string key, float volume, float gap, float pitchJitter = 0.06f)
        {
            if (string.IsNullOrEmpty(key)) return false;
            float last;
            if (LastByKey.TryGetValue(key, out last) && Time.time - last < gap) return false;
            LastByKey[key] = Time.time;
            Am.Play(key, Mouth, volume, AudioChannel.Efectos, pitchJitter, 0.1f);
            return true;
        }

        void Update()
        {
            if (_brain == null || Am == null) return;
            var st = _brain.Current;
            bool dead = st == EnemyBrain.State.Dead;
            float dist = Dist;
            bool near = dist < HearRange;

            Loops(dead, dist);
            if (dead) { _last = st; return; }

            // the toad king wakes in his cave
            bool dormant = _brain.Dormant;
            if (_kit.boss && _wasDormant && !dormant && near && Time.time - _lastWake > 30f)
            {
                _lastWake = Time.time;
                _alertUntil = Time.time + 6f;
                Say(_kit.alerta, 1f, 1f, 0.02f);
            }
            _wasDormant = dormant;

            // alert: it saw or heard the hero and goes for him
            bool chasing = st == EnemyBrain.State.Chase;
            bool wasLooking = _last == EnemyBrain.State.Idle || _last == EnemyBrain.State.Investigate || _last == EnemyBrain.State.Search;
            bool engaged = chasing || st == EnemyBrain.State.Attack;
            if (engaged && wasLooking && near && Time.time > _alertUntil)
            {
                _alertUntil = Time.time + 8f;
                if (_kit.boss && Time.time - _lastWake < 60f) Say(_kit.voz, 1f, 1f);
                else Say(_kit.alerta, _kit.voiceVol * 1.2f, 0.5f);
                _voiceTimer = Random.Range(3f, 6f);
            }

            // attack: wind-up now, the blow at the end of the wind-up
            if (st == EnemyBrain.State.Attack && _last != EnemyBrain.State.Attack)
            {
                _attackClock = 0f;
                if (near) Say(_kit.ataque, _kit.voiceVol, 0.15f);
            }
            if (_attackClock >= 0f)
            {
                if (st != EnemyBrain.State.Attack) _attackClock = -1f;
                else
                {
                    _attackClock += Mathf.Min(Time.deltaTime, 0.05f);     // same clock as the brain
                    if (_attackClock >= _brain.AttackStartupNow)
                    {
                        _attackClock = -1f;
                        if (near) Say(_kit.golpe, 0.85f, 0.05f);
                        if (!string.IsNullOrEmpty(_kit.recarga)) _reloadAt = Time.time + _kit.recargaAt;
                    }
                }
            }

            // the reload after the shot (only if it is still standing)
            if (_reloadAt > 0f && Time.time >= _reloadAt)
            {
                _reloadAt = -1f;
                if (near && st != EnemyBrain.State.Dead) Say(_kit.recarga, 0.8f, 0.1f);
            }

            // a voice now and then while the hero is around (never while hidden or asleep)
            if (!dormant && dist < VoiceRange && !string.IsNullOrEmpty(_kit.voz))
            {
                _voiceTimer -= Time.deltaTime;
                if (_voiceTimer <= 0f)
                {
                    bool busy = chasing || st == EnemyBrain.State.Attack;
                    _voiceTimer = busy ? Random.Range(3f, 6.5f) : Random.Range(6f, 13f);
                    if (st != EnemyBrain.State.Attack) Say(_kit.voz, _kit.voiceVol * (busy ? 1f : 0.8f), 1.2f);
                }
            }

            Steps(dist);
            _last = st;
        }

        void Steps(float dist)
        {
            Vector3 p = transform.position;
            Vector3 d = p - _lastPos;
            d.y = 0f;
            _lastPos = p;
            if (string.IsNullOrEmpty(_kit.paso) || dist > StepRange) { _walked = 0f; return; }
            float m = d.magnitude;
            if (m > 2f) { _walked = 0f; return; }            // teleported (lair change, respawn)
            _walked += m;
            if (_walked < _kit.stride) return;
            _walked -= _kit.stride;
            string key = _kit.paso == "surface" ? "paso_" + HeroAudio.SurfaceName(HeroAudio.SurfaceAt(p)) : _kit.paso;
            var s = Am.Play(key, p + Vector3.up * 0.2f, _kit.stepVol, AudioChannel.Efectos, 0.06f, 0.2f);
            if (s != null) s.pitch *= _kit.stepPitch;
        }

        void Loops(bool dead, float dist)
        {
            if (_aura != null)
            {
                float target = dead || dist > 16f ? 0f : 0.45f;
                _aura.volume = Mathf.MoveTowards(_aura.volume, target, Time.deltaTime * (dead ? 0.3f : 0.6f));
            }
            if (_snore != null)
            {
                float target = !dead && _brain.Dormant && _brain.IsCalm && dist < 30f ? 0.8f : 0f;
                _snore.volume = Mathf.MoveTowards(_snore.volume, target, Time.deltaTime * 0.8f);
            }
        }

        void OnDamaged(float amount, Vector2 dir)
        {
            if (Am == null || Time.time < _hurtUntil || Dist > HearRange) return;
            _hurtUntil = Time.time + 0.35f;
            Am.Play(_kit.dano, Mouth, _kit.voiceVol, AudioChannel.Efectos, 0.07f, 0.1f);
        }

        void OnDied()
        {
            if (Am == null || Dist > HearRange) return;
            Am.Play(_kit.muerte, Mouth, _kit.boss ? 1f : _kit.voiceVol * 1.1f, AudioChannel.Efectos, _kit.boss ? 0f : 0.05f, 0f);
        }
    }
}
