CREATE DATABASE IF NOT EXISTS online_judge;
USE online_judge;

CREATE TABLE IF NOT EXISTS users (
    user_id         INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    email           VARCHAR(100) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            ENUM('user','admin') DEFAULT 'user',
    created_at      DATETIME DEFAULT NOW(),
    problems_solved INT DEFAULT 0,
    coins           INT DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessions (
    session_id  VARCHAR(64) PRIMARY KEY,
    user_id     INT NOT NULL,
    created_at  DATETIME DEFAULT NOW(),
    expires_at  DATETIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS problems (
    problem_id      INT AUTO_INCREMENT PRIMARY KEY,
    title           VARCHAR(200) NOT NULL,
    statement       TEXT         NOT NULL,
    input_format    TEXT,
    output_format   TEXT,
    constraints_text TEXT,
    difficulty      ENUM('easy','medium','hard') NOT NULL,
    time_limit_ms   INT DEFAULT 1000,
    memory_limit_kb INT DEFAULT 262144,
    created_by      INT,
    is_public       BOOLEAN DEFAULT TRUE,
    created_at      DATETIME DEFAULT NOW(),
    FOREIGN KEY (created_by) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS test_cases (
    tc_id           INT AUTO_INCREMENT PRIMARY KEY,
    problem_id      INT NOT NULL,
    input_data      LONGTEXT NOT NULL,
    expected_output LONGTEXT NOT NULL,
    is_sample       BOOLEAN DEFAULT FALSE,
    score_weight    FLOAT DEFAULT 1.0,
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS submissions (
    sub_id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    problem_id      INT NOT NULL,
    language        ENUM('cpp','java','python') NOT NULL DEFAULT 'cpp',
    code            LONGTEXT NOT NULL,
    verdict         ENUM('AC','WA','TLE','MLE','RE','CE','IE') NOT NULL DEFAULT 'IE',
    runtime_ms      INT,
    memory_kb       INT,
    compile_error   TEXT,
    submitted_at    DATETIME DEFAULT NOW(),
    FOREIGN KEY (user_id)    REFERENCES users(user_id)    ON DELETE CASCADE,
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS tags (
    tag_id  INT AUTO_INCREMENT PRIMARY KEY,
    name    VARCHAR(50) NOT NULL UNIQUE,
    color   VARCHAR(7) DEFAULT '#6c757d'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS problem_tags (
    problem_id  INT NOT NULL,
    tag_id      INT NOT NULL,
    PRIMARY KEY (problem_id, tag_id),
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id)     REFERENCES tags(tag_id)          ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contests (
    contest_id  INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    start_time  DATETIME NOT NULL,
    end_time    DATETIME NOT NULL,
    created_by  INT,
    created_at  DATETIME DEFAULT NOW(),
    FOREIGN KEY (created_by) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contest_problems (
    contest_id  INT NOT NULL,
    problem_id  INT NOT NULL,
    points      INT DEFAULT 100,
    sort_order  INT DEFAULT 0,
    PRIMARY KEY (contest_id, problem_id),
    FOREIGN KEY (contest_id) REFERENCES contests(contest_id) ON DELETE CASCADE,
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE INDEX idx_submissions_user    ON submissions(user_id);
CREATE INDEX idx_submissions_problem ON submissions(problem_id);
CREATE INDEX idx_submissions_verdict ON submissions(verdict);
CREATE INDEX idx_test_cases_problem  ON test_cases(problem_id);
CREATE INDEX idx_sessions_expiry     ON sessions(expires_at);

CREATE TABLE IF NOT EXISTS battles (
    battle_id       INT AUTO_INCREMENT PRIMARY KEY,
    problem_id      INT NOT NULL,
    status          ENUM('waiting', 'in_progress', 'finished') DEFAULT 'waiting',
    winner_id       INT,
    created_at      DATETIME DEFAULT NOW(),
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE,
    FOREIGN KEY (winner_id) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS battle_participants (
    battle_id       INT NOT NULL,
    user_id         INT NOT NULL,
    joined_at       DATETIME DEFAULT NOW(),
    PRIMARY KEY (battle_id, user_id),
    FOREIGN KEY (battle_id) REFERENCES battles(battle_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dsa_sheets (
    sheet_id        INT AUTO_INCREMENT PRIMARY KEY,
    title           VARCHAR(100) NOT NULL,
    description     TEXT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dsa_sheet_problems (
    sheet_id        INT NOT NULL,
    topic           VARCHAR(100) NOT NULL,
    problem_id      INT NOT NULL,
    sort_order      INT DEFAULT 0,
    PRIMARY KEY (sheet_id, problem_id),
    FOREIGN KEY (sheet_id) REFERENCES dsa_sheets(sheet_id) ON DELETE CASCADE,
    FOREIGN KEY (problem_id) REFERENCES problems(problem_id) ON DELETE CASCADE
) ENGINE=InnoDB;
