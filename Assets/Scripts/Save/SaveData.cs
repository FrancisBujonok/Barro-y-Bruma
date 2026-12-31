using System;

namespace BrumaPx.Save
{
    /// <summary>
    /// Everything a saved game holds, written as JSON (JsonUtility) to one file. Items, pieces and weapons are kept
    /// by their Id and found again through SaveCatalog. Places in the world (a door, a chest on the ground, a piece
    /// of furniture) are kept by a key made from where they stand, because the map builds them again the same way.
    /// </summary>
    [Serializable]
    public sealed class SaveData
    {
        // 2 (2026-12-31): slow levels, and each one that settles gives a note for the branches
        public int version = 1;
        public int chapter = 1;
        public string savedAt = string.Empty;
        public string refuge = string.Empty;
        public float playSeconds;

        // where the hero is (the refuge he rested at) and where he comes back if he falls
        public float x, z, yaw;

        // time and weather
        public float timeOfDay = 16f;
        public int weather;
        public bool autoWeather = true;

        // what he carries: the four belt pockets ("" when empty) and the bag
        public string[] beltIds = new string[0];
        public int[] beltCounts = new int[0];
        public string[] bagIds = new string[0];
        public int[] bagCounts = new int[0];

        // what he owns and wears (one entry per slot, "" when nothing), and what he holds
        public string[] wardrobe = new string[0];
        public string[] worn = new string[0];
        public string weapon = string.Empty;
        public string shield = string.Empty;
        // every weapon and shield he owns (empty in games saved before 2026-12-25: only what he holds)
        public string[] arsenal = new string[0];
        // who he was before the coach (HeroOrigin); "" = no background
        public string background = string.Empty;
        // what he learned (HeroGrowth): experience, the level he had when he last slept, points to spend and what each
        // stat was raised (in the order of HeroStat). Games saved before 2026-12-25 start at level 1.
        public int experience;
        public int settledLevel = 1;
        public int statPoints;
        public int[] statsRaised = new int[0];

        // the body against the Bruma
        public float resistance = -1f;
        public float palliate;
        public float[] levels = new float[0];
        public int[] wounds = new int[0];
        public float[] bandages = new float[0];
        public int[] woundOrder = new int[0];

        // skills
        public int points;
        public string[] learned = new string[0];
        // what the notes used up (HeroSkills): the day the winter hide held a wound, and the lance until he sleeps
        public int hideDay;
        public bool lanceSpent;

        // the world
        public string[] killed = new string[0];
        public string[] lootTaken = new string[0];
        public string[] doorsBroken = new string[0];
        public string[] doorsUnlocked = new string[0];
        public string[] wardrobesOpened = new string[0];
        public string[] emptied = new string[0];
        public Leftover[] leftovers = new Leftover[0];
        public string[] plagueIds = new string[0];
        public int[] plagueStates = new int[0];

        // the chapter's story (ChapterState) and the diary of the notebook (Journal); chapterHours -1: not started
        public int jump;
        public float chapterHours = -1f;
        public float chapterStartHour = 16f;
        public float jumpAtHours;
        // sleep (since 2026-12-25): hours count when he last woke up, nights slept, and nights after the last jump
        public float wokeAtHours = -8f;
        public int nights;
        public int extraNights;
        public string[] flags = new string[0];
        public int[] journalDays = new int[0];
        public string[] journalTitles = new string[0];
        public string[] journalTexts = new string[0];
        public string[] journalDone = new string[0];
        // the hero's coins (Purse)
        public int coins;
        // what is left on the merchants' shelves (Merchants): "merchant:item" and how many
        public string[] tradeKeys = new string[0];
        public int[] tradeCounts = new int[0];
    }

    /// <summary>What was left inside a piece of furniture because it did not fit in the bag.</summary>
    [Serializable]
    public sealed class Leftover
    {
        public string key = string.Empty;
        public string[] itemIds = new string[0];
        public int[] counts = new int[0];
        public string armor = string.Empty;
    }
}
