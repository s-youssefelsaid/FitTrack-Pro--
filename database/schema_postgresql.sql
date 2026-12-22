CREATE TABLE users (
	user_id SERIAL NOT NULL, 
	full_name VARCHAR(60) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	password_hash VARCHAR(128) NOT NULL, 
	height_cm NUMERIC(5, 1), 
	preferred_routine_category VARCHAR(20), 
	registration_date DATE NOT NULL, 
	failed_login_count INTEGER NOT NULL, 
	first_failed_at TIMESTAMP WITHOUT TIME ZONE, 
	lockout_until TIMESTAMP WITHOUT TIME ZONE, 
	water_target_ml INTEGER, 
	PRIMARY KEY (user_id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE fitness_goals (
	goal_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	goal_type VARCHAR(12) NOT NULL, 
	title VARCHAR(80) NOT NULL, 
	target_value NUMERIC(8, 1) NOT NULL, 
	unit VARCHAR(10) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE, 
	status VARCHAR(8) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (goal_id), 
	CONSTRAINT ck_goal_type CHECK (goal_type IN ('CALORIES','FREQUENCY','DURATION','WEIGHT')), 
	CONSTRAINT ck_goal_status CHECK (status IN ('ACTIVE','INACTIVE')), 
	CONSTRAINT ck_goal_dates CHECK (end_date IS NULL OR end_date >= start_date), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_fitness_goals_user_id ON fitness_goals (user_id);

CREATE TABLE foods (
	food_id SERIAL NOT NULL, 
	food_name VARCHAR(60) NOT NULL, 
	serving_description VARCHAR(60) NOT NULL, 
	calories_per_serving NUMERIC(7, 2) NOT NULL, 
	protein_g NUMERIC(6, 2), 
	carbs_g NUMERIC(6, 2), 
	fat_g NUMERIC(6, 2), 
	source VARCHAR(6) NOT NULL, 
	owner_user_id INTEGER, 
	PRIMARY KEY (food_id), 
	CONSTRAINT ck_food_source CHECK (source IN ('SYSTEM','CUSTOM')), 
	CONSTRAINT ck_food_owner CHECK ((source = 'SYSTEM' AND owner_user_id IS NULL) OR (source = 'CUSTOM' AND owner_user_id IS NOT NULL)), 
	CONSTRAINT ck_food_cal CHECK (calories_per_serving BETWEEN 0 AND 5000), 
	FOREIGN KEY(owner_user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_foods_owner_user_id ON foods (owner_user_id);

CREATE TABLE reminders (
	reminder_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	reminder_type VARCHAR(8) NOT NULL, 
	reminder_time TIME WITHOUT TIME ZONE NOT NULL, 
	days_of_week VARCHAR(13) NOT NULL, 
	label VARCHAR(40), 
	is_active BOOLEAN NOT NULL, 
	PRIMARY KEY (reminder_id), 
	CONSTRAINT ck_reminder_type CHECK (reminder_type IN ('WORKOUT','MEAL')), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_reminders_user_id ON reminders (user_id);

CREATE TABLE water_entries (
	water_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	entry_date DATE NOT NULL, 
	amount_ml INTEGER NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (water_id), 
	CONSTRAINT ck_water_amount CHECK (amount_ml BETWEEN 50 AND 5000), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_water_entries_entry_date ON water_entries (entry_date);

CREATE INDEX ix_water_entries_user_id ON water_entries (user_id);

CREATE TABLE weight_entries (
	weight_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	measurement_date DATE NOT NULL, 
	weight_kg NUMERIC(4, 1) NOT NULL, 
	note VARCHAR(200), 
	PRIMARY KEY (weight_id), 
	CONSTRAINT uq_weight_user_date UNIQUE (user_id, measurement_date), 
	CONSTRAINT ck_weight_range CHECK (weight_kg BETWEEN 20 AND 400), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_weight_entries_user_id ON weight_entries (user_id);

CREATE TABLE workout_routines (
	routine_id SERIAL NOT NULL, 
	owner_user_id INTEGER NOT NULL, 
	title VARCHAR(60) NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	description VARCHAR(500), 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (routine_id), 
	CONSTRAINT uq_routine_owner_title UNIQUE (owner_user_id, title), 
	CONSTRAINT ck_routine_category CHECK (category IN ('Strength','Cardio','Flexibility','HIIT','Mixed','Other')), 
	FOREIGN KEY(owner_user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_workout_routines_owner_user_id ON workout_routines (owner_user_id);

CREATE TABLE favorite_routines (
	favorite_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	routine_id INTEGER NOT NULL, 
	saved_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (favorite_id), 
	CONSTRAINT uq_favorite UNIQUE (user_id, routine_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	FOREIGN KEY(routine_id) REFERENCES workout_routines (routine_id) ON DELETE CASCADE
);

CREATE INDEX ix_favorite_routines_user_id ON favorite_routines (user_id);

CREATE TABLE meal_entries (
	meal_entry_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	food_id INTEGER NOT NULL, 
	meal_date DATE NOT NULL, 
	meal_type VARCHAR(10) NOT NULL, 
	serving_quantity NUMERIC(5, 2) NOT NULL, 
	food_name_snapshot VARCHAR(60) NOT NULL, 
	estimated_calories NUMERIC(8, 2) NOT NULL, 
	estimated_protein NUMERIC(7, 2), 
	estimated_carbs NUMERIC(7, 2), 
	estimated_fat NUMERIC(7, 2), 
	nutrition_complete BOOLEAN NOT NULL, 
	notes VARCHAR(200), 
	PRIMARY KEY (meal_entry_id), 
	CONSTRAINT ck_meal_qty CHECK (serving_quantity BETWEEN 0.1 AND 50), 
	CONSTRAINT ck_meal_type CHECK (meal_type IN ('Breakfast','Lunch','Dinner','Snack')), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	FOREIGN KEY(food_id) REFERENCES foods (food_id) ON DELETE RESTRICT
);

CREATE INDEX ix_meal_entries_meal_date ON meal_entries (meal_date);

CREATE INDEX ix_meal_entries_user_id ON meal_entries (user_id);

CREATE TABLE routine_exercises (
	item_id SERIAL NOT NULL, 
	routine_id INTEGER NOT NULL, 
	sequence_number INTEGER NOT NULL, 
	exercise_name VARCHAR(60) NOT NULL, 
	target_sets INTEGER NOT NULL, 
	target_repetitions INTEGER NOT NULL, 
	target_resistance NUMERIC(6, 2), 
	PRIMARY KEY (item_id), 
	CONSTRAINT ck_rex_sets CHECK (target_sets BETWEEN 1 AND 20), 
	CONSTRAINT ck_rex_reps CHECK (target_repetitions BETWEEN 1 AND 200), 
	FOREIGN KEY(routine_id) REFERENCES workout_routines (routine_id) ON DELETE CASCADE
);

CREATE INDEX ix_routine_exercises_routine_id ON routine_exercises (routine_id);

CREATE TABLE routine_shares (
	share_id SERIAL NOT NULL, 
	routine_id INTEGER NOT NULL, 
	recipient_user_id INTEGER NOT NULL, 
	shared_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	revoked_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (share_id), 
	FOREIGN KEY(routine_id) REFERENCES workout_routines (routine_id) ON DELETE CASCADE, 
	FOREIGN KEY(recipient_user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE INDEX ix_routine_shares_recipient_user_id ON routine_shares (recipient_user_id);

CREATE INDEX ix_routine_shares_routine_id ON routine_shares (routine_id);

CREATE TABLE smart_recommendations (
	recommendation_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	rule_id VARCHAR(5) NOT NULL, 
	message VARCHAR(300) NOT NULL, 
	explanation VARCHAR(600) NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	status VARCHAR(9) NOT NULL, 
	dismissed_at TIMESTAMP WITHOUT TIME ZONE, 
	goal_id INTEGER, 
	routine_id INTEGER, 
	PRIMARY KEY (recommendation_id), 
	CONSTRAINT ck_rec_rule CHECK (rule_id IN ('SR-01','SR-02','SR-03','SR-04')), 
	CONSTRAINT ck_rec_status CHECK (status IN ('ACTIVE','DISMISSED')), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	FOREIGN KEY(goal_id) REFERENCES fitness_goals (goal_id) ON DELETE SET NULL, 
	FOREIGN KEY(routine_id) REFERENCES workout_routines (routine_id) ON DELETE SET NULL
);

CREATE INDEX ix_smart_recommendations_user_id ON smart_recommendations (user_id);

CREATE TABLE workouts (
	workout_id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	workout_date DATE NOT NULL, 
	activity_type VARCHAR(20) NOT NULL, 
	duration_minutes INTEGER NOT NULL, 
	notes VARCHAR(500), 
	routine_id INTEGER, 
	PRIMARY KEY (workout_id), 
	CONSTRAINT ck_workout_duration CHECK (duration_minutes BETWEEN 1 AND 600), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	FOREIGN KEY(routine_id) REFERENCES workout_routines (routine_id) ON DELETE SET NULL
);

CREATE INDEX ix_workouts_routine_id ON workouts (routine_id);

CREATE INDEX ix_workouts_user_id ON workouts (user_id);

CREATE INDEX ix_workouts_workout_date ON workouts (workout_date);

CREATE TABLE exercise_entries (
	exercise_id SERIAL NOT NULL, 
	workout_id INTEGER NOT NULL, 
	sequence_number INTEGER NOT NULL, 
	exercise_name VARCHAR(60) NOT NULL, 
	sets INTEGER NOT NULL, 
	repetitions INTEGER NOT NULL, 
	resistance NUMERIC(6, 2), 
	notes VARCHAR(200), 
	PRIMARY KEY (exercise_id), 
	CONSTRAINT ck_ex_sets CHECK (sets BETWEEN 1 AND 20), 
	CONSTRAINT ck_ex_reps CHECK (repetitions BETWEEN 1 AND 200), 
	CONSTRAINT ck_ex_res CHECK (resistance IS NULL OR resistance BETWEEN 0 AND 1000), 
	FOREIGN KEY(workout_id) REFERENCES workouts (workout_id) ON DELETE CASCADE
);

CREATE INDEX ix_exercise_entries_workout_id ON exercise_entries (workout_id);
