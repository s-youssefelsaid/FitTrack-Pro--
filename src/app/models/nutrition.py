from ..extensions import db


class Food(db.Model):
    __tablename__ = "foods"

    food_id = db.Column(db.Integer, primary_key=True)
    food_name = db.Column(db.String(60), nullable=False)
    serving_description = db.Column(db.String(60), nullable=False)
    calories_per_serving = db.Column(db.Numeric(7, 2), nullable=False)
    protein_g = db.Column(db.Numeric(6, 2))
    carbs_g = db.Column(db.Numeric(6, 2))
    fat_g = db.Column(db.Numeric(6, 2))
    source = db.Column(db.String(6), nullable=False, default="SYSTEM")
    owner_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                              index=True)

    __table_args__ = (
        db.CheckConstraint("source IN ('SYSTEM','CUSTOM')", name="ck_food_source"),
        db.CheckConstraint(
            "(source = 'SYSTEM' AND owner_user_id IS NULL) OR "
            "(source = 'CUSTOM' AND owner_user_id IS NOT NULL)", name="ck_food_owner"),
        db.CheckConstraint("calories_per_serving BETWEEN 0 AND 5000", name="ck_food_cal"),
    )

    @property
    def is_custom(self) -> bool:
        return self.source == "CUSTOM"


class MealEntry(db.Model):
    __tablename__ = "meal_entries"

    meal_entry_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"),
                        nullable=False, index=True)
    food_id = db.Column(db.Integer, db.ForeignKey("foods.food_id", ondelete="RESTRICT"),
                        nullable=False)
    meal_date = db.Column(db.Date, nullable=False, index=True)
    meal_type = db.Column(db.String(10), nullable=False)
    serving_quantity = db.Column(db.Numeric(5, 2), nullable=False)
    food_name_snapshot = db.Column(db.String(60), nullable=False)
    estimated_calories = db.Column(db.Numeric(8, 2), nullable=False)
    estimated_protein = db.Column(db.Numeric(7, 2))
    estimated_carbs = db.Column(db.Numeric(7, 2))
    estimated_fat = db.Column(db.Numeric(7, 2))
    nutrition_complete = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.String(200))

    food = db.relationship("Food")

    __table_args__ = (
        db.CheckConstraint("serving_quantity BETWEEN 0.1 AND 50", name="ck_meal_qty"),
        db.CheckConstraint("meal_type IN ('Breakfast','Lunch','Dinner','Snack')",
                           name="ck_meal_type"),
    )

    def apply_snapshot(self, food: Food) -> None:
        q = float(self.serving_quantity)
        self.food_name_snapshot = food.food_name
        self.estimated_calories = round(float(food.calories_per_serving) * q, 2)

        def scaled(v):
            return None if v is None else round(float(v) * q, 2)

        self.estimated_protein = scaled(food.protein_g)
        self.estimated_carbs = scaled(food.carbs_g)
        self.estimated_fat = scaled(food.fat_g)
        self.nutrition_complete = None not in (food.protein_g, food.carbs_g, food.fat_g)
