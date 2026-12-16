-- Create database
CREATE DATABASE IF NOT EXISTS meadow_brawlers;
USE meadow_brawlers;

-- Create game_state table
CREATE TABLE IF NOT EXISTS game_state (
    id INT AUTO_INCREMENT PRIMARY KEY,
    player_id VARCHAR(255) UNIQUE,
    level INT DEFAULT 1,
    points INT DEFAULT 0,
    coins INT DEFAULT 0,
    sword_level INT DEFAULT 1,
    gun_level INT DEFAULT 0,
    max_health INT DEFAULT 100,
    food_count INT DEFAULT 1,
    weapon VARCHAR(20) DEFAULT 'sword',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Insert default save slot
INSERT INTO game_state (player_id, level, points, coins, sword_level, gun_level, max_health, food_count, weapon)
VALUES ('default_save', 1, 0, 0, 1, 0, 100, 1, 'sword')
ON DUPLICATE KEY UPDATE player_id = player_id;
