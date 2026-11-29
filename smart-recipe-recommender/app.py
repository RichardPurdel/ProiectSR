
from flask import Flask, render_template, request
from recommender import recommend_recipes

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():

    ingredients = ""
    recommendations = []
    top_n = 5
    searched = False

    if request.method == "POST":

        ingredients = request.form.get(
            "ingredients", ""
        ).strip()

        top_n = request.form.get(
            "top_n", 5, type=int
        )

        top_n = max(1, min(top_n, 20))

        if ingredients:

            searched = True

            recommendations = recommend_recipes(
                ingredients,
                top_n
            )

    return render_template(
        "index.html",
        ingredients=ingredients,
        recommendations=recommendations,
        top_n=top_n,
        searched=searched
    )


if __name__ == "__main__":
    app.run(debug=True)
