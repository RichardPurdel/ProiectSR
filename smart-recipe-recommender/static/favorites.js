document.addEventListener("DOMContentLoaded", () => {

    const favoriteButtons = document.querySelectorAll(
        ".favorite-button"
    );

    const favoritesGrid = document.getElementById(
        "favorite-recipes-grid"
    );

    const totalFavorites = document.getElementById(
        "total-favorites"
    );

    const emptyState = document.getElementById(
        "favorites-empty-state"
    );


    // Update the number of favorite recipes

    function updateFavoritesCount() {

        if (!favoritesGrid) return;

        const count = favoritesGrid.querySelectorAll(
            ".recipe-card"
        ).length;

        if (totalFavorites) {

            totalFavorites.textContent = count;

        }

        if (emptyState) {

            emptyState.hidden = count > 0;

        }

    }


    favoriteButtons.forEach(button => {

        const url = button.dataset.favoriteUrl;

        const recipeCard = button.closest(".recipe-card");

        const message = recipeCard.querySelector(
            ".favorite-message"
        );

        let isFavorite = button.getAttribute(
            "aria-pressed"
        ) === "true";

        let loading = false;


        // Update the favorite button

        function updateButton(value) {

            isFavorite = value;

            button.classList.toggle(
                "active",
                isFavorite
            );

            button.setAttribute(
                "aria-pressed",
                String(isFavorite)
            );

            const label = isFavorite
                ? "Remove from favorites"
                : "Add to favorites";

            button.setAttribute("aria-label", label);

            button.title = label;

        }


        // Display status messages

        function showMessage(text, type) {

            if (!message) return;

            message.textContent = text;

            message.className =
                `favorite-message ${type}`;

        }


        // Add or remove a favorite recipe

        async function toggleFavorite() {

            if (loading) return;

            loading = true;

            button.disabled = true;

            const method = isFavorite
                ? "DELETE"
                : "POST";

            showMessage("Updating favorites...", "");

            try {

                const response = await fetch(url, {

                    method: method,

                    headers: {
                        "Accept": "application/json"
                    }

                });

                if (response.redirected) {

                    throw new Error(
                        "Please log in again."
                    );

                }

                const data = await response.json()
                    .catch(() => null);

                if (!response.ok || !data || !data.success) {

                    throw new Error(
                        data?.error ||
                        "Unable to update favorites."
                    );

                }

                updateButton(data.is_favorite);


                // Remove the card on My Favorites page

                if (favoritesGrid && !isFavorite) {

                    recipeCard.remove();

                    updateFavoritesCount();

                } else {

                    showMessage(
                        isFavorite
                            ? "Saved to My Favorites!"
                            : "Removed from My Favorites.",
                        "success"
                    );

                }

            } catch (error) {

                showMessage(
                    error.message,
                    "error"
                );

            } finally {

                loading = false;

                button.disabled = false;

            }

        }


        button.addEventListener(
            "click",
            toggleFavorite
        );

    });


    updateFavoritesCount();

});