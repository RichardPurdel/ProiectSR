document.addEventListener("DOMContentLoaded", () => {

    const ratingBoxes = document.querySelectorAll(".rating-box");

    const ratedRecipesGrid = document.getElementById(
        "rated-recipes-grid"
    );

    const totalRatings = document.getElementById(
        "total-ratings"
    );

    const emptyState = document.getElementById(
        "ratings-empty-state"
    );


    // Update the number of rated recipes

    function updateRatedRecipesCount() {

        if (!ratedRecipesGrid) return;

        const count = ratedRecipesGrid.querySelectorAll(
            ".recipe-card"
        ).length;

        if (totalRatings) {

            totalRatings.textContent = count;

        }

        if (emptyState) {

            emptyState.hidden = count > 0;

        }

    }


    ratingBoxes.forEach(box => {

        const url = box.dataset.ratingUrl;

        const stars = box.querySelectorAll(".rating-star");

        const personalRating = box.querySelector(
            ".personal-rating"
        );

        const averageRating = box.querySelector(
            ".average-rating"
        );

        const removeButton = box.querySelector(
            ".remove-rating"
        );

        const message = box.querySelector(
            ".rating-message"
        );

        const recipeCard = box.closest(".recipe-card");

        let currentRating = Number(
            box.querySelector(
                '.rating-star[aria-pressed="true"]'
            )?.dataset.rating || 0
        );

        let loading = false;


        // Highlight rating stars

        function highlightStars(rating) {

            stars.forEach(star => {

                const value = Number(star.dataset.rating);

                star.classList.toggle(
                    "active",
                    value <= rating
                );

            });

        }


        // Update the rating interface

        function updateRating(data) {

            currentRating = data.user_rating || 0;

            highlightStars(currentRating);

            stars.forEach(star => {

                star.setAttribute(
                    "aria-pressed",
                    Number(star.dataset.rating) === currentRating
                        ? "true"
                        : "false"
                );

            });

            personalRating.textContent = currentRating
                ? `Your rating: ${currentRating}/5`
                : "Select your rating";


            // Update average rating

            if (data.rating_count > 0) {

                const label = data.rating_count === 1
                    ? "rating"
                    : "ratings";

                averageRating.textContent =
                    `Average rating: ${data.average_rating}/5 ` +
                    `(${data.rating_count} ${label})`;

            } else {

                averageRating.textContent = "No ratings yet";

            }

            removeButton.hidden = currentRating === 0;


            // Update rating badge on My Ratings page

            if (ratedRecipesGrid && recipeCard) {

                const ratingBadge = recipeCard.querySelector(
                    ".score"
                );

                if (ratingBadge && currentRating > 0) {

                    ratingBadge.textContent =
                        `★ ${currentRating}/5`;

                }

            }

        }


        // Display status messages

        function showMessage(text, type) {

            message.textContent = text;

            message.className = `rating-message ${type}`;

        }


        // Disable buttons while processing

        function setLoading(value) {

            loading = value;

            stars.forEach(star => {

                star.disabled = value;

            });

            removeButton.disabled = value;

        }


        // Save or update rating

        async function saveRating(rating) {

            if (loading) return;

            setLoading(true);

            showMessage("Saving rating...", "");

            try {

                const response = await fetch(url, {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json",
                        "Accept": "application/json"
                    },

                    body: JSON.stringify({
                        rating: rating
                    })

                });

                if (response.redirected) {

                    throw new Error("Please log in again.");

                }

                const data = await response.json()
                    .catch(() => null);

                if (!response.ok || !data || !data.success) {

                    throw new Error(
                        data?.error || "Unable to save rating."
                    );

                }

                updateRating(data);

                showMessage(
                    "Rating saved successfully!",
                    "success"
                );

            } catch (error) {

                showMessage(error.message, "error");

                highlightStars(currentRating);

            } finally {

                setLoading(false);

            }

        }


        // Remove rating

        async function deleteRating() {

            if (loading) return;

            setLoading(true);

            showMessage("Removing rating...", "");

            try {

                const response = await fetch(url, {

                    method: "DELETE",

                    headers: {
                        "Accept": "application/json"
                    }

                });

                if (response.redirected) {

                    throw new Error("Please log in again.");

                }

                const data = await response.json()
                    .catch(() => null);

                if (!response.ok || !data || !data.success) {

                    throw new Error(
                        data?.error || "Unable to remove rating."
                    );

                }

                updateRating(data);


                // Remove card only on My Ratings page

                if (ratedRecipesGrid && recipeCard) {

                    recipeCard.remove();

                    updateRatedRecipesCount();

                } else {

                    showMessage(
                        "Rating removed successfully!",
                        "success"
                    );

                }

            } catch (error) {

                showMessage(error.message, "error");

            } finally {

                setLoading(false);

            }

        }


        // Star events

        stars.forEach(star => {

            star.addEventListener("click", () => {

                const rating = Number(star.dataset.rating);

                saveRating(rating);

            });


            star.addEventListener("mouseenter", () => {

                if (!loading) {

                    highlightStars(
                        Number(star.dataset.rating)
                    );

                }

            });

        });


        // Restore the saved rating

        box.querySelector(".rating-stars")
            .addEventListener("mouseleave", () => {

                highlightStars(currentRating);

            });


        // Remove rating button

        removeButton.addEventListener(
            "click",
            deleteRating
        );

    });


    // Initialize rated recipes count

    updateRatedRecipesCount();

});