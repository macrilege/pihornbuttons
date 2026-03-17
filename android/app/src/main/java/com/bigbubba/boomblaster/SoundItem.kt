package com.bigbubba.boomblaster

data class SoundItem(
    val fileName: String,
    val displayName: String,
    val category: String
) {
    companion object {
        fun allSounds(): List<SoundItem> = listOf(
            // Back to the Future
            SoundItem("1-21-gigawatts.mp3", "1.21 Gigawatts!", "Movies"),
            SoundItem("doc-88-miles-per-hour.mp3", "88 Miles Per Hour", "Movies"),

            // Austin Powers
            SoundItem("austin_behave.mp3", "Oh Behave!", "Movies"),

            // Star Wars
            SoundItem("chubacca.mp3", "Chewbacca Roar", "Star Wars"),
            SoundItem("chewbaca-1.mp3", "Chewbacca Roar 2", "Star Wars"),
            SoundItem("darthvader_circleiscomplete.mp3", "Circle Is Complete", "Star Wars"),
            SoundItem("luke-leiya.mp3", "Luke & Leia", "Star Wars"),
            SoundItem("r2d2.mp3", "R2-D2 Beeps", "Star Wars"),
            SoundItem("vader-iam-your-father.mp3", "I Am Your Father", "Star Wars"),
            SoundItem("yoda_doordonot.mp3", "Do or Do Not", "Star Wars"),

            // Mario
            SoundItem("mario-1up-wii.wav", "Mario 1-Up", "Games"),
            SoundItem("mario-coin-sound.mp3", "Mario Coin", "Games"),
            SoundItem("mario-invincible.mp3", "Mario Invincible Star", "Games"),
            SoundItem("mario-jump-sound.mp3", "Mario Jump", "Games"),

            // Pokemon
            SoundItem("pikachu-pika.mp3", "Pikachu!", "Games"),

            // TV / Sci-Fi
            SoundItem("knight-all-systems.mp3", "KITT All Systems", "TV"),
            SoundItem("knight-rider-theme.mp3", "Knight Rider Theme", "TV"),
            SoundItem("star-trek-theme.mp3", "Star Trek Theme", "TV"),
            SoundItem("trek-space-the-final.mp3", "Space: The Final Frontier", "TV"),

            // Action Movies
            SoundItem("clint-eastwood.mp3", "Clint Eastwood", "Movies"),
            SoundItem("terminator-cybernetic.mp3", "Cybernetic Organism", "Movies"),
            SoundItem("robocop-thankyou.mp3", "RoboCop Thank You", "Movies"),
            SoundItem("fifth-element-meat.mp3", "Fifth Element", "Movies"),
            SoundItem("thx.mp3", "THX Deep Note", "Movies"),
        )

        fun categories(): List<String> = allSounds().map { it.category }.distinct()
    }
}
