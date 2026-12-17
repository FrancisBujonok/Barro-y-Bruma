using BrumaPx.Data;
using BrumaPx.Save;
using UnityEngine;

namespace BrumaPx.Player
{
    /// <summary>Third part of HeroBody: what a saved game keeps of the body (Bruma by zone, wounds, resistance).</summary>
    public sealed partial class HeroBody
    {
        public void WriteTo(SaveData d)
        {
            if (_level == null) return;
            d.levels = (float[])_level.Clone();
            d.wounds = new int[_wound.Length];
            for (int i = 0; i < _wound.Length; i++) d.wounds[i] = (int)_wound[i];
            d.bandages = (float[])_bandageLeft.Clone();
            d.woundOrder = _woundOrder.ToArray();
            d.resistance = _resistance;
            d.palliate = _palliateLeft;
        }

        public void ReadFrom(SaveData d)
        {
            if (_level == null || tuning == null) return;
            int n = _level.Length;
            for (int i = 0; i < n; i++)
            {
                float lv = d.levels != null && i < d.levels.Length ? d.levels[i] : 0f;
                SetLevel(i, lv, false);
                _wound[i] = d.wounds != null && i < d.wounds.Length ? (WoundState)d.wounds[i] : WoundState.None;
                _bandageLeft[i] = d.bandages != null && i < d.bandages.Length ? d.bandages[i] : 0f;
            }
            _woundOrder.Clear();
            if (d.woundOrder != null)
                for (int i = 0; i < d.woundOrder.Length; i++)
                {
                    int z = d.woundOrder[i];
                    if (z >= 0 && z < n && (_wound[z] == WoundState.Open || _wound[z] == WoundState.Cleaned) && !_woundOrder.Contains(z))
                        _woundOrder.Add(z);
                }
            _resistance = d.resistance >= 0f ? Mathf.Clamp(d.resistance, 0f, tuning.MaxResistance) : tuning.MaxResistance;
            _palliateLeft = Mathf.Max(0f, d.palliate);
            _sinceExposure = 0f;
            _wasDead = false;
            RecomputeMods();
        }
    }
}
