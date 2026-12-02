export const registerUser = (username, email, password) => {
    return API.post("auth/register/", {
        username,
        email,
        password,
    });
};

export const loginUser = (username, password) =>
    API.post("token/", {
        username,
        password,
    });


